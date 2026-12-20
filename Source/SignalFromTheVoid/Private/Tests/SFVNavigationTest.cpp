#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "AI/SFVEnemyComponent.h"
#include "AIController.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "NavigationSystem.h"
#include "NavMesh/NavMeshBoundsVolume.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVNavigationTest, "SFV.Integration.Navigation",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVNavigationTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!World || World->WorldType != EWorldType::Game || !World->GetMapName().EndsWith(TEXT("L_Relay"))
        || !FParse::Param(FCommandLine::Get(), TEXT("SFVNavQA")))
    {
        AddInfo(TEXT("Use Scripts/UE.bat nav in a dedicated editor game process."));
        return true;
    }
    auto* Navigation = UNavigationSystemV1::GetCurrent(World);
    auto* PC = World->GetFirstPlayerController();
    APawn* Player = PC ? PC->GetPawn() : nullptr;
    if (!TestNotNull(TEXT("Navigation system"), Navigation) || !TestNotNull(TEXT("Player"), Player)) return false;

    // Give the existing corridor transient navigation bounds. Never edit or save the source world.
    const FVector Origin = Player->GetActorLocation();
    const FVector Home = Origin + FVector(145., 0., 5.);
    const FVector Goal = Origin + FVector(705., 0., 0.);
    FActorSpawnParameters Spawn;
    Spawn.ObjectFlags |= RF_Transient;
    auto* Bounds = World->SpawnActor<ANavMeshBoundsVolume>(Origin + FVector(430., 0., 0.), FRotator::ZeroRotator, Spawn);
    if (!TestNotNull(TEXT("Transient bounds"), Bounds)) return false;
    auto* Box = NewObject<UBoxComponent>(Bounds);
    Box->SetupAttachment(Bounds->GetRootComponent());
    Box->SetCanEverAffectNavigation(false);
    Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Box->SetBoxExtent(FVector(580., 340., 250.));
    Box->RegisterComponent();
    Navigation->OnNavigationBoundsUpdated(Bounds);

    // Registration of navigation bounds is processed by the next navigation tick.
    const auto Volume = MakeWeakObjectPtr(Bounds);
    AddCommand(new FDelayedFunctionLatentCommand([this, Volume, Home, Goal, Spawn]()
    {
        auto* Scene = Volume.IsValid() ? Volume->GetWorld() : nullptr;
        auto* Nav = Scene ? UNavigationSystemV1::GetCurrent(Scene) : nullptr;
        if (!TestNotNull(TEXT("Navigation world"), Nav)) return;
        Nav->Build();
        FNavLocation Destination;
        if (!TestTrue(TEXT("Corridor on NavMesh"), Nav->ProjectPointToNavigation(Goal, Destination, FVector(75., 75., 180.))))
            return;
        auto* Guard = Scene->SpawnActor<ACharacter>(Home, FRotator::ZeroRotator, Spawn);
        if (!TestNotNull(TEXT("Temp NPC"), Guard)) return;
        Guard->SpawnDefaultController();
        if (!TestNotNull(TEXT("NPC possessed"), Cast<AAIController>(Guard->GetController())))
        {
            Guard->Destroy();
            return;
        }
        auto* Brain = NewObject<USFVEnemyComponent>(Guard);
        Brain->bNavigate = true;
        Brain->AcceptanceRadius = 25.f;
        Brain->MemorySeconds = 4.f;
        Brain->RegisterComponent();
        Scene->GetSubsystem<USFVNoiseSubsystem>()->ReportNoise(Destination.Location, 1.f, nullptr);
        TestTrue(TEXT("Alarm received"), Brain->Intent == ESFVIntent::Investigate);
        AddCommand(new FFunctionLatentCommand([this, Home, Goal, NPC = MakeWeakObjectPtr(Guard),
            Start = FPlatformTime::Seconds(), bArrived = false]() mutable
        {
            if (!NPC.IsValid()) { AddError(TEXT("Lost guard")); return true; }
            const auto* Rules = NPC->FindComponentByClass<USFVEnemyComponent>();
            const auto Position = NPC->GetActorLocation();
            bArrived |= Rules && Rules->Intent == ESFVIntent::Investigate && FVector::Dist2D(Position, Goal) < 100.;
            const bool bReturned = Rules && Rules->Intent == ESFVIntent::Duty && FVector::Dist2D(Position, Home) < 100.;
            if (!bReturned && FPlatformTime::Seconds() - Start < 12.) return false;
            TestTrue(TEXT("Reached noise across doorway"), bArrived);
            TestTrue(TEXT("Reached home after memory expired"), bReturned);
            if (bArrived && bReturned) AddInfo(TEXT("SFV_NAV completed round trip"));
            NPC->Destroy();
            // This process exits with the test. The play world owns its transient
            // bounds until teardown. Removing the last volume here rebuilds a zero-size mesh.
            return true;
        }));
    }, .5f));
    return true;
}

#endif
