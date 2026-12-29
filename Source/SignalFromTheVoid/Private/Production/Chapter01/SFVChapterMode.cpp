#include "SFVChapterMode.h"

#include "SFVChapterSet.h"
#include "SFVChapterSlide.h"
#include "Components/BoxComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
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
    Set.Box({1400,0,160}, {20,600,320}, Set.Plaster, true);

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
    return LOCTEXT("Reached", "КПП   /   D-17 получен. Проверка входа завершена");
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
