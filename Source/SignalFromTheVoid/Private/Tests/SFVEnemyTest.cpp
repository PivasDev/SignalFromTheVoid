#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "AI/SFVEnemyComponent.h"
#include "Components/BoxComponent.h"
#include "GameFramework/PlayerController.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVEnemyTest, "SFV.Prototype.Enemy",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVEnemyTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* PC = World->GetFirstPlayerController();
    APawn* Subject = PC ? PC->GetPawn() : nullptr;
    if (!TestNotNull(TEXT("Subject"), Subject)) return false;
    auto* Guard = World->SpawnActor<AActor>();
    auto* Root = NewObject<USceneComponent>(Guard);
    Guard->SetRootComponent(Root);
    Root->RegisterComponent();
    const FVector Home = Subject->GetActorLocation() - FVector(100, 0, 0);
    Guard->SetActorLocation(Home);
    auto* Brain = NewObject<USFVEnemyComponent>(Guard);
    Brain->RegisterComponent();
    auto* Sounds = World->GetSubsystem<USFVNoiseSubsystem>();
    Sounds->ReportNoise(Home + FVector(1000, 0, 0), 1.f, Subject);
    Brain->Evaluate(Subject, .2f);
    TestTrue(TEXT("No pursuit without a witnessed violation"), Brain->Intent == ESFVIntent::Duty);
    Sounds->ReportNoise(Home + FVector(0, 100, 0), 1.f, Subject);
    TestTrue(TEXT("Near noise investigated"), Brain->Intent == ESFVIntent::Investigate);
    Brain->bViolation = true;
    Brain->Evaluate(Subject, .2f);
    TestTrue(TEXT("Visible violation"), Brain->Intent == ESFVIntent::Intercept);
    const FVector Known = Brain->Destination;
    Sounds->ReportNoise(Home, 1.f, Subject);
    TestTrue(TEXT("Direct sight has priority"), Brain->Destination == Known);
    auto* Wall = World->SpawnActor<AActor>();
    auto* Box = NewObject<UBoxComponent>(Wall);
    Box->SetWorldLocation(Home + FVector(50, 0, 0));
    Box->SetBoxExtent(FVector(10));
    Box->SetCollisionResponseToAllChannels(ECR_Block);
    Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Box->RegisterComponent();
    Brain->Evaluate(Subject, .2f);
    TestTrue(TEXT("Wall breaks sight"), Brain->Intent == ESFVIntent::Search && Brain->Destination == Known);
    Wall->Destroy();
    Guard->SetActorRotation(FRotator(0, 180, 0));
    Brain->Evaluate(Subject, Brain->MemorySeconds);
    TestTrue(TEXT("Behind observer, return home"), Brain->Intent == ESFVIntent::Duty && Brain->Destination.Equals(Home));
    Guard->Destroy();
    Sounds->ReportNoise(Home, 1.f, Subject);
    return true;
}

#endif
