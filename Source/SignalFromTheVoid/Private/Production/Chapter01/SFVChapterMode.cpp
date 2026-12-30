#include "SFVChapterMode.h"

#include "SFVChapterPickup.h"
#include "SFVChapterSet.h"
#include "SFVChapterSlide.h"
#include "SFVChapterTray.h"
#include "Components/BoxComponent.h"
#include "Components/InputComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Power/SFVPowerPanel.h"
#include "Production/Save/SFVRunSave.h"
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

bool ASFVChapterMode::ValidateCheckpoint(const USFVRunSave& Save) const
{
    using namespace SFVChapter;
    // A fact and the physical ownership of a one-shot item cannot disagree.
    const auto Has = [&Save](FName Id) { return Save.Facts.Contains(Id); };
    for (const auto& Pair : Controls)
    {
        const auto* Record = Save.Parts.Find(Pair.Key);
        if (!Record) return false;
        const bool bActive = Record->Values.FindRef(TEXT("Active")) != 0;
        if ((Pair.Key != Lamp || bActive) && bActive != Has(Pair.Key)) return false;
        if (!Has(Pair.Key)) continue;
        for (FName Required : Pair.Value->Event.RequiresAll)
            if (!Has(Required)) return false;
        for (FName Excluded : Pair.Value->Event.Excludes)
            if (Has(Excluded)) return false;
    }
    for (FName Fact : Save.Facts)
        if (!Controls.Contains(Fact) && Fact != Duplicate) return false;
    if (Has(Duplicate) && (!Has(Reader) || !Has(ReturnBox))) return false;
    return !Has(SFVChapter::Exit) || Has(Staff) || Has(Socket);
}

void ASFVChapterMode::OnCall(USFVUsePoint* Point, APlayerController* User)
{
    AnswerUntil = GetWorld()->GetTimeSeconds() + 3.5;
}

bool ASFVChapterMode::IsAnswering() const
{
    return GetWorld()->GetTimeSeconds() < AnswerUntil;
}

void ASFVChapterMode::StartPlay()
{
    Super::StartPlay();
    if (auto* Player = GetWorld()->GetFirstPlayerController())
    {
        EnableInput(Player);
        InputComponent->BindKey(EKeys::Enter, IE_Pressed, this, &ThisClass::RestartFromLift);
    }
}

void ASFVChapterMode::RestartFromLift()
{
    if (bFinished && !UGameplayStatics::IsGamePaused(this))
        UGameplayStatics::OpenLevel(this, TEXT("/Engine/Maps/Entry"), true, TEXT("game=/Script/SignalFromTheVoid.SFVChapterMode"));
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
    Set.Housing();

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
    auto* Dock = World->SpawnActor<ASFVChapterPickup>(FVector(995,-223,138), FRotator(0,90,0));
    if (!Lift || !Latch || !Dock)
    {
        ErrorMessage = TEXT("Cannot create chapter controls");
        return;
    }
    Register(*Lift, SFVChapter::Lift, NAME_None, LOCTEXT("OpenLift", "Раздвинуть створки"));
    Lift->Setup(true);
    Lift->Point->SetRelativeRotation(FRotator(0,180,0));
    Set.Button(*Lift, {-38,108,131});
    Lift->ActiveOffset = {4,0,0};
    Set.Box({161,108,101}, {12,31,21}, Set.Ink);
    Set.Box({153,108,101}, {8,24,16}, Set.Red);
    Set.Sign(LOCTEXT("Stop", "STOP"), {148.7,108,101}, 180, 7);
    Set.Box({0,0,0}, {5,120,18}, Set.Red, false, Lift->SafetyBar);
    for (double Y : {-45.,-15.,15.,45.})
        Set.Box({-2.6,Y,0}, {.3,12,17}, Set.Paper, false, Lift->SafetyBar);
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

    Register(*Latch, SFVChapter::Latch, SFVChapter::Card, LOCTEXT("Latch", "Отвести засов КПП"));
    Latch->LockedPrompt = LOCTEXT("NeedCard", "Сначала заберите пропуск из считывателя 214");
    Latch->Setup(false);
    Latch->Point->SetRelativeRotation(FRotator(0,180,0));
    Set.Button(*Latch, {-17.09,102,121});
    Latch->ActiveOffset = {4,0,0};
    Set.Box({0,0,0}, {8,120,39}, Set.Red, false, Latch->Right);
    for (double Y : {-45.,-15.,15.,45.})
        Set.Box({-4.5,Y,0}, {1,11,37}, Set.Paper, false, Latch->Right);

    Register(*Dock, SFVChapter::Dock, SFVChapter::Latch, LOCTEXT("Take", "Снять D-17 с колодки"));
    Dock->Configure(ESFVChapterItem::Decoder);
    Set.Button(*Dock, FVector::ZeroVector, true);

    using namespace SFVChapter;
    Corridor = World->SpawnActor<ASFVDoor>(FVector(1416,58,0), FRotator(0,180,0));
    Bypass = World->SpawnActor<ASFVDoor>(FVector(3216,58,0), FRotator(0,180,0));
    auto* Return = World->SpawnActor<ASFVChapterSlide>(FVector(2000,-600,0), FRotator::ZeroRotator);
    Panel = World->SpawnActor<ASFVPowerPanel>(FVector(2078,570,132), FRotator::ZeroRotator);
    if (!Corridor || !Panel || !Bypass || !Return)
    {
        ErrorMessage = TEXT("Cannot create chapter service equipment");
        return;
    }
    Corridor->State->PersistentId = Transit;
    Bypass->State->PersistentId = Gate;
    Panel->State->PersistentId = Feeder;
    Set.Door(*Corridor);
    Set.Door(*Bypass);
    Bypass->Front->SetRelativeLocation({34,136,121});
    Bypass->Rear->SetRelativeLocation({-5,136,121});
    Register(*Return, Loop, Reader, LOCTEXT("ReturnPass", "Открыть короткий проход к посту"));
    Return->LockedPrompt = LOCTEXT("NoReport","Заберите рапорт из терминала 214");
    Return->Setup(true);
    Set.Button(*Return, {34,-102,128});
    for (auto* Leaf : {Return->Left.Get(), Return->Right.Get()})
    {
        Set.Box({0,0,0}, {6,60,220}, Set.Paint, false, Leaf);
        Set.Box({3.5,0,-13}, {1,58,12}, Set.Ochre, false, Leaf);
    }
    Seal = Set.Box({1142,-232,148}, {94,2,8}, Set.Red);
    SecondCard = Set.Box({1142,-232,147}, {40,2,26}, Set.Paper);
    Set.Feeder(*Panel, Switches);
    PostLight = Set.Lamp({1136,-790,205}, {1.f,.63f,.28f}, 1500, 250);
    WorkLight = Set.Lamp({2300,160,262}, {.79f,1.f,.85f}, 2500, 610);
    CommsLight = Set.Lamp({2300,-689,185}, {.41f,.84f,1.f}, 450, 260);

    const auto Station = [this, World, &Set, &Register](FName Id, FName Requires,
        FVector Location, double Yaw, FText Prompt, FText Locked)
    {
        UClass* Type = ASFVControl::StaticClass();
        if (Id == SFVChapter::ReturnBox) Type = ASFVChapterTray::StaticClass();
        if (Id == SFVChapter::Intercom) Type = ASFVChapterIntercom::StaticClass();
        if (Id == SFVChapter::Socket) Type = ASFVChapterLine::StaticClass();
        if (Id == SFVChapter::Card || Id == SFVChapter::Reader) Type = ASFVChapterPickup::StaticClass();
        auto* Control = World->SpawnActor<ASFVControl>(Type, Location, FRotator(0,Yaw,0));
        if (!Control) return false;
        Register(*Control, Id, Requires, Prompt);
        if (auto* Item = Cast<ASFVChapterPickup>(Control))
            Item->Configure(Id == SFVChapter::Card ? ESFVChapterItem::Pass : ESFVChapterItem::Receipt);
        Control->LockedPrompt = Locked;
        Set.Button(*Control, FVector::ZeroVector);
        Control->OnChanged.AddDynamic(this, &ThisClass::RefreshControl);
        return true;
    };
    if (!Station(Intercom, SFVChapter::Lift, {766.51,-112,127}, 180, LOCTEXT("Answer","Принять заявку 214"),
            LOCTEXT("LiftClosed","Откройте лифт"))
        || !Station(Card, Intercom, {759,169,125}, 180, LOCTEXT("Card","Забрать пропуск со сколом"),
            LOCTEXT("NoOrder","Ответьте на вызов слева от прохода"))
        || !Station(ReturnBox, SFVChapter::Dock, {1142,-226,119}, 90, LOCTEXT("Tray","Осмотреть ячейку 214"),
            LOCTEXT("NeedDevice","Сначала снимите D-17"))
        || !Station(Lamp, ReturnBox, {1110,-782,137}, 90, LOCTEXT("Light","Включить лампу 04"),
            LOCTEXT("NeedTray","Сначала осмотрите ячейку на КПП"))
        || !Station(CCTV, Lamp, {967,-789,135}, 90, LOCTEXT("Inspect","Сверить экран LIVE с лампой 04"),
            LOCTEXT("NeedLight","Включите лампу справа"))
        || !Station(Speaker, CCTV, {1800,-24,119}, 90, LOCTEXT("Identify","D-17   /   Проверить источник 17"),
            LOCTEXT("NeedCCTV","Сначала сверьте монитор на посту"))
        || !Station(Reader, Speaker, {2300,-751,137}, 90, LOCTEXT("Print","Сверить заявку 214 и забрать рапорт"),
            LOCTEXT("NeedSource","Проверьте источник 17 в коридоре"))
        || !Station(Staff, Duplicate, {2880,239,132}, -90, LOCTEXT("Show","А   /   Показать пропуск и корешок дежурному"),
            LOCTEXT("NoProof","Нужны рапорт и сверка ячейки 214"))
        || !Station(Socket, Duplicate, {3000,239,132}, -90, LOCTEXT("Divert","Б   /   LINE   Подключить D-17 к гнезду"),
            LOCTEXT("NotReady","Сначала проверьте дубликат на КПП"))
        || !Station(Exit, Duplicate, {4194,0,133}, 180, LOCTEXT("End","Подтвердить выход из сектора"),
            LOCTEXT("Check","Нет подтверждённого расхождения")))
    {
        ErrorMessage = TEXT("Cannot create chapter use points");
        return;
    }
    FindControl(Staff)->Event.RequiresAll.Append({Card, Reader});
    FindControl(Intercom)->Point->OnUsed.AddDynamic(this, &ThisClass::OnCall);
    FindControl(Staff)->Event.Excludes.Add(Socket);
    FindControl(Socket)->Event.Excludes.Add(Staff);
    Line = CastChecked<ASFVChapterLine>(FindControl(Socket));
    Line->Setup();
    Set.LineSelector(*Line->Selector, DeskMark, SpeakerMark);
    Line->OnLineChanged.AddDynamic(this, &ThisClass::OnLine);
    Set.Pass(*FindControl(Card));
    FindControl(Exit)->HoldSeconds = .65f;
    Panel->OnPowerChanged.AddDynamic(this, &ThisClass::RefreshPower);
    RefreshControl(false, true);
}

void ASFVChapterMode::RefreshControl(bool bActive, bool bRestoring)
{
    if (bRestoring) AnswerUntil = 0.;
    PostLight->SetVisibility(FindControl(SFVChapter::Lamp)->IsActive());
    Corridor->SetPowered(FindControl(SFVChapter::CCTV)->IsActive());
    // The printer can only be used in a different room, out of sight of the sealed tray.
    const bool bPrinted = FindControl(SFVChapter::Reader)->IsActive();
    Seal->SetVisibility(!bPrinted);
    SecondCard->SetVisibility(bPrinted);
    const bool bAdmitted = FindControl(SFVChapter::Staff)->IsActive() || FindControl(SFVChapter::Socket)->IsActive();
    Bypass->SetPowered(bAdmitted);
    FindControl(SFVChapter::Exit)->Point->bEnabled = bAdmitted;
    const bool bEnded = FindControl(SFVChapter::Exit)->IsActive();
    if (bEnded != bFinished)
    {
        bFinished = bEnded;
        if (auto* Player = GetWorld()->GetFirstPlayerController()) Player->SetIgnoreMoveInput(bFinished);
    }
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
    // The dead socket stays in focus and says why it refuses.
    Line->SetPowered(Panel->HasCommsPower(), bRestoring);
    RefreshLine();
}

void ASFVChapterMode::OnLine(ESFVLinePhase Phase, ESFVLineRoute Route, ESFVLineResult Result, bool bRestoring)
{
    RefreshLine();
}

void ASFVChapterMode::RefreshLine()
{
    const bool bLive = Line->GetPhase() != ESFVLinePhase::Unplugged;
    DeskMark->SetVisibility(bLive && Line->GetRoute() == ESFVLineRoute::Desk);
    SpeakerMark->SetVisibility(bLive && Line->GetRoute() == ESFVLineRoute::Speaker);
}

FText ASFVChapterMode::Objective() const
{
    const auto* Story = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    if (const auto* LiftDrive = Cast<ASFVChapterSlide>(FindControl(SFVChapter::Lift)); LiftDrive && LiftDrive->IsStopped())
        return LOCTEXT("Stopped", "Стоп   /   Освободите проём и ещё раз нажмите E на красной кнопке");
    if (!Story->Has(SFVChapter::Lift))
    {
        const auto* Player = UGameplayStatics::GetPlayerPawn(this, 0);
        if (Player && Player->GetActorLocation().X > 145.)
            return LOCTEXT("Back", "Отступите на шаг и посмотрите на кнопку справа от створок");
        return LOCTEXT("Cab", "Лифт   /   Нажмите E на жёлтой кнопке справа");
    }
    if (!Story->Has(SFVChapter::Intercom)) return LOCTEXT("Call", "Приёмная   /   Ответьте по переговорнику слева от прохода 03");
    if (!Story->Has(SFVChapter::Card)) return LOCTEXT("Evacuated", "«Квартира 214. Заявитель выбыл»   /   Заберите пропуск справа, под номером 214");
    if (!Story->Has(SFVChapter::Latch)) return LOCTEXT("Lobby", "Пропуск 471 со сколом   /   Отведите засов справа от прохода 03");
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
    if (Story->Has(Reader))
    {
        const auto* Player = UGameplayStatics::GetPlayerPawn(this, 0);
        const FVector At = Player ? Player->GetActorLocation() : FVector::ZeroVector;
        if (!Story->Has(Duplicate))
        {
            if (!Story->Has(Loop) && At.X > 1950 && At.Y < -100)
                return LOCTEXT("Receipt", "По рапорту ваш пропуск уже сдан   /   Откройте проход 08 слева от терминала");
            return LOCTEXT("Revisit", "Вернитесь через пост 04 и сверьте ячейку 214 рядом с колодкой");
        }
        if (!Bypass->IsPowered())
        {
            if (At.X < 2600)
                return LOCTEXT("Duplicate", "Пломба сорвана. За стеклом пропуск без скола   /   Через 05 к посту A и B в конце коридора");
            if (Line->GetPhase() == ESFVLinePhase::Unplugged && !Panel->HasCommsPower())
                return LOCTEXT("NoLine", "LINE без питания   /   Покажите рапорт на A или включите связь на щите 06");
            if (const FText Status = Line->Status(); !Status.IsEmpty()) return Status;
            return LOCTEXT("Decide", "Дежурный   /   A — показать корешок. B — отвлечь вызовом LINE");
        }
        if (Bypass->IsObstructed()) return LOCTEXT("Retry", "Отойдите от створки 10 и повторите открытие");
        if (At.X > 3230.) return LOCTEXT("Finish", "«Принял. Покинул сектор»   /   Подтвердите выход в комнате 214");
        return Story->Has(Staff) ? LOCTEXT("Signed", "Расхождение заверено   /   Откройте обход 10 кнопкой слева")
            : LOCTEXT("Diverted", "Дежурный ушёл на вызов   /   Откройте обход 10 кнопкой слева");
    }
    if (Panel->IsTripped()) return LOCTEXT("Trip", "Защита   /   Отключите ввод и свет. Удерживайте E на красной вставке");
    if (Panel->IsLightOn()) return LOCTEXT("Swap", "Щит 06   /   Отключите свет (7) перед включением связи (6)");
    if (!Panel->HasCommsPower()) return LOCTEXT("Power", "Источник шагов — динамик   /   Щитовая 06 справа. Включите ввод и связь (6)");
    return LOCTEXT("PrintReport", "Связь включена   /   Через 07 к терминалу 214 за коридором");
}

#undef LOCTEXT_NAMESPACE
