#include "SFVChapterMode.h"

#include "SFVChapterSet.h"
#include "SFVChapterSlide.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Power/SFVPowerPanel.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "SFVChapter"

ASFVChapterMode::ASFVChapterMode()
{
    ChapterId = TEXT("Ch01");
    HUDClass = ASFVChapterHUD::StaticClass();
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Shape(TEXT("/Engine/BasicShapes/Cube"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Base(TEXT("/Engine/BasicShapes/BasicShapeMaterial"));
    Cube = Shape.Object;
    Surface = Base.Object;
}

AActor* ASFVChapterMode::ChoosePlayerStart_Implementation(AController* Player)
{
    return Entrance ? Entrance.Get() : Super::ChoosePlayerStart_Implementation(Player);
}

ASFVControl* ASFVChapterMode::FindControl(FName Id) const
{
    return Controls.FindRef(Id);
}

void ASFVChapterMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
    Super::InitGame(MapName, Options, ErrorMessage);
    auto* World = GetWorld();
    GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->Restore({});
    Entrance = World->SpawnActor<APlayerStart>(FVector(0,0,94), FRotator::ZeroRotator);
    if (!Entrance || !Cube || !Surface)
    {
        ErrorMessage = TEXT("Missing chapter fixture resources");
        return;
    }
    Entrance->PlayerStartTag = TEXT("Lift");
    FSFVChapterSet Set(World, Cube, Surface);
    Set.Arrival();
    Set.Service();

    const auto Register = [this](ASFVControl& Target, FName Id, FName Requires, const FText& Prompt)
    {
        Target.State->PersistentId = Id;
        Target.Event.Id = Id;
        Target.bOneShot = true;
        Target.Point->Prompt = Prompt;
        if (!Requires.IsNone()) Target.Event.RequiresAll.Add(Requires);
        Controls.Add(Id, &Target);
    };

    auto* Lift = World->SpawnActor<ASFVChapterSlide>(FVector(195,0,0), FRotator::ZeroRotator);
    auto* Latch = World->SpawnActor<ASFVChapterSlide>(FVector(777,0,0), FRotator::ZeroRotator);
    auto* Dock = World->SpawnActor<ASFVControl>(FVector(995,-223,138), FRotator(0,90,0));
    if (!Lift || !Latch || !Dock)
    {
        ErrorMessage = TEXT("Cannot create chapter controls");
        return;
    }
    Register(*Lift, SFVChapter::Lift, NAME_None, LOCTEXT("OpenLift", "Раздвинуть створки"));
    Lift->Setup(true);
    Lift->Point->SetRelativeRotation(FRotator(0,180,0));
    Set.Button(*Lift, {-38,108,131});
    for (auto* Leaf : {Lift->Left.Get(), Lift->Right.Get()})
    {
        const double Side = Leaf == Lift->Right ? 1. : -1.;
        Set.Box({0,0,0}, {6,60,220}, Set.Steel, false, Leaf);
        Set.Box({-3.5,26*Side,0}, {1,4,218}, Set.Ink, false, Leaf);
        Set.Box({-3.5,0,-28}, {1,60,8}, Set.Ochre, false, Leaf);
        Set.Box({-4,-28*Side,0}, {2,3,218}, Set.Ink, false, Leaf);
        for (int32 I = 0; I < 5; ++I)
            Set.Box({-3.5,0,77.-5*I}, {1,31,2}, Set.Ink, false, Leaf);
    }

    Register(*Latch, SFVChapter::Latch, SFVChapter::Lift, LOCTEXT("Latch", "Отвести засов КПП"));
    Latch->Setup(false);
    Latch->Point->SetRelativeRotation(FRotator(0,180,0));
    Set.Button(*Latch, {-17.09,102,121});
    Latch->ActiveOffset = {4,0,0};
    Set.Box({0,0,0}, {8,120,39}, Set.Red, false, Latch->Right);
    for (double Y : {-45.,-15.,15.,45.})
        Set.Box({-4.5,Y,0}, {1,11,37}, Set.Paper, false, Latch->Right);

    Register(*Dock, SFVChapter::Dock, SFVChapter::Latch, LOCTEXT("Take", "Снять D-17 с колодки"));
    Set.Button(*Dock, FVector::ZeroVector, true);

    using namespace SFVChapter;
    Corridor = World->SpawnActor<ASFVDoor>(FVector(1416,58,0), FRotator(0,180,0));
    Panel = World->SpawnActor<ASFVPowerPanel>(FVector(2078,570,132), FRotator::ZeroRotator);
    if (!Corridor || !Panel)
    {
        ErrorMessage = TEXT("Cannot create chapter service equipment");
        return;
    }
    Corridor->State->PersistentId = Transit;
    Panel->State->PersistentId = Feeder;
    Set.Door(*Corridor);
    Set.Feeder(*Panel, Switches);
    PostLight = Set.Lamp({1136,-790,205}, {1.f,.63f,.28f}, 1500, 250);
    WorkLight = Set.Lamp({2300,160,262}, {.79f,1.f,.85f}, 2500, 610);
    CommsLight = Set.Lamp({2300,-689,185}, {.41f,.84f,1.f}, 450, 260);

    const auto Station = [this, World, &Set, &Register](FName Id, FName Requires,
        FVector Location, double Yaw, FText Prompt, FText Locked)
    {
        auto* Control = World->SpawnActor<ASFVControl>(Location, FRotator(0,Yaw,0));
        if (!Control) return false;
        Register(*Control, Id, Requires, Prompt);
        Control->LockedPrompt = Locked;
        Set.Button(*Control, FVector::ZeroVector);
        Control->OnChanged.AddDynamic(this, &ThisClass::RefreshControl);
        return true;
    };
    if (!Station(ReturnBox, SFVChapter::Dock, {1142,-226,119}, 90, LOCTEXT("Tray","Осмотреть ячейку 214"),
            LOCTEXT("NeedDevice","Сначала снимите D-17"))
        || !Station(Lamp, ReturnBox, {1110,-782,137}, 90, LOCTEXT("Light","Включить лампу 04"),
            LOCTEXT("NeedTray","Сначала осмотрите ячейку на КПП"))
        || !Station(CCTV, Lamp, {967,-789,135}, 90, LOCTEXT("Inspect","Сверить экран LIVE с лампой 04"),
            LOCTEXT("NeedLight","Включите лампу справа"))
        || !Station(Speaker, CCTV, {1800,-24,119}, 90, LOCTEXT("Identify","D-17   /   Проверить источник 17"),
            LOCTEXT("NeedCCTV","Сначала сверьте монитор на посту"))
        || !Station(Reader, Speaker, {2300,-751,137}, 90, LOCTEXT("Print","Сверить заявку 214 и забрать рапорт"),
            LOCTEXT("NeedSource","Проверьте источник 17 в коридоре")))
    {
        ErrorMessage = TEXT("Cannot create chapter use points");
        return;
    }
    Panel->OnPowerChanged.AddDynamic(this, &ThisClass::RefreshPower);
    RefreshControl(false, true);
}

void ASFVChapterMode::RefreshControl(bool bActive, bool bRestoring)
{
    PostLight->SetVisibility(FindControl(SFVChapter::Lamp)->IsActive());
    Corridor->SetPowered(FindControl(SFVChapter::CCTV)->IsActive());
    RefreshPower(bRestoring);
}

void ASFVChapterMode::RefreshPower(bool bRestoring)
{
    WorkLight->SetVisibility(Panel->HasLightPower());
    CommsLight->SetVisibility(Panel->HasCommsPower());
    const bool bRaised[] = { Panel->IsMainOn(), Panel->IsCommsOn(), Panel->IsLightOn(), Panel->IsTripped() };
    for (int32 I=0; I<Switches.Num(); ++I)
        Switches[I]->SetRelativeLocation(FVector(0,0,bRaised[I] ? 12 : -12));
    auto* Printer = FindControl(SFVChapter::Reader);
    Printer->Point->bEnabled = Printer->IsActive() || Panel->HasCommsPower();
}

FText ASFVChapterMode::Objective() const
{
    const auto* Story = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    if (!Story->Has(SFVChapter::Lift))
    {
        const auto* Player = UGameplayStatics::GetPlayerPawn(this, 0);
        if (Player && Player->GetActorLocation().X > 145.)
            return LOCTEXT("Back", "Отступите на шаг и посмотрите на кнопку справа от створок");
        return LOCTEXT("Cab", "Лифт   /   Нажмите E на жёлтой кнопке справа");
    }
    if (!Story->Has(SFVChapter::Latch)) return LOCTEXT("Lobby", "Приёмная   /   Отведите засов справа от прохода 03");
    if (!Story->Has(SFVChapter::Dock)) return LOCTEXT("Post", "КПП   /   Снимите D-17 с колодки у левого окна");
    using namespace SFVChapter;
    if (!Story->Has(ReturnBox)) return LOCTEXT("CheckTray", "D-17 получен   /   Осмотрите ячейку 214 справа от колодки");
    if (!Story->Has(Lamp)) return LOCTEXT("FindPost", "Ячейка пуста, пломба цела   /   Через проход 04 к лампе на посту");
    if (!Story->Has(CCTV)) return LOCTEXT("Compare", "Лампа 04 горит   /   Сверьте её с экраном LIVE слева");
    if (Corridor->IsObstructed()) return LOCTEXT("Blocked", "Освободите ход двери 05 и снова нажмите E на кнопке");
    if (!Story->Has(Speaker))
    {
        if (!Corridor->IsOpen()) return LOCTEXT("ToHall", "На экране темно   /   Вернитесь через 04 и откройте дверь 05 слева от проёма");
        return LOCTEXT("Source", "Техкоридор   /   Проверьте решётку 17 на левой стене");
    }
    if (Story->Has(Reader)) return LOCTEXT("Receipt", "Рапорт 214   /   Ваш пропуск уже сдан. Корешок у вас");
    if (Panel->IsTripped()) return LOCTEXT("Trip", "Защита   /   Отключите ввод и свет. Удерживайте E на красной вставке");
    if (Panel->IsLightOn()) return LOCTEXT("Swap", "Щит 06   /   Отключите свет (7) перед включением связи (6)");
    if (!Panel->HasCommsPower()) return LOCTEXT("Power", "Источник шагов — динамик   /   Щитовая 06 справа. Включите ввод и связь (6)");
    return LOCTEXT("PrintReport", "Связь включена   /   Через 07 к терминалу 214 за коридором");
}

void ASFVChapterHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Chapter = GetWorld()->GetAuthGameMode<ASFVChapterMode>();
    if (!Canvas || !Chapter || UGameplayStatics::IsGamePaused(this)) return;
    const float S = FMath::Clamp(FMath::Min(Canvas->SizeX/1280.f, Canvas->SizeY/720.f), .65f, 2.5f);
    const FLinearColor Light(.92f,.92f,.83f), Amber(1.f,.63f,.19f), Dark(.009f,.019f,.019f,.90f);
    auto* Font = GEngine->GetMediumFont();
    const auto Line = [this, S, Font, Dark](const FText& Text, float Y, FLinearColor Color)
    {
        const FString Message = Text.ToString();
        float W, H;
        GetTextSize(Message, W, H, Font, S);
        DrawRect(Dark, 24*S, Y - 6*S, W + 24*S, H + 12*S);
        DrawText(Message, Color, 36*S, Y, Font, S);
    };
    Line(LOCTEXT("Order", "01    /    СПУСК       ЗАЯВКА 214"), 30*S, Amber);
    Line(Chapter->Objective(), 62*S, Light);
    Line(LOCTEXT("Keys", "WASD   Шаг      E   Действие      P   Пауза"), Canvas->SizeY-62*S, Light);
}

#undef LOCTEXT_NAMESPACE
