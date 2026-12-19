#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Interaction/SFVInteraction.h"
#include "Interaction/SFVUsePoint.h"
#include "Tests/AutomationCommon.h"
#include "Components/BoxComponent.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVFoundationTest, "SFV.Prototype.Foundation",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVFoundationTest::RunTest(const FString& Parameters)
{
    const FSFVInteraction Use{100., .8};
    const FVector Y(0, 1, 0);
    TestTrue(TEXT("Rotated surface at limit"), Use.InCone(FVector::ZeroVector, Y, 100.*Y, -Y));
    TestFalse(TEXT("Back of surface"), Use.InCone(FVector::ZeroVector, Y, Y, Y));
    TestFalse(TEXT("Beyond reach"), Use.InCone(FVector::ZeroVector, Y, 101.*Y, -Y));
    TestFalse(TEXT("Looking away"), Use.InCone(FVector::ZeroVector, -Y, Y, -Y));
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!World || !World->GetFirstPlayerController()) return false;
    auto* PC = World->GetFirstPlayerController();
    auto* Registry = World->GetSubsystem<USFVInteractionSubsystem>();
    FVector Eye;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Eye, Rotation);
    auto* Object = World->SpawnActor<AActor>();
    auto* Point = NewObject<USFVUsePoint>(Object);
    Point->bTwoSided = true;
    Point->SetWorldLocation(Eye + Rotation.Vector() * 65.);
    Point->RegisterComponent();
    TestTrue(TEXT("Independent object can receive E"), Registry->Resolve(PC) == Point && Registry->Use(PC));
    Point->bEnabled = false;
    TestFalse(TEXT("Disabled target unavailable"), Registry->Resolve(PC) == Point);
    Point->bEnabled = true;
    auto* Blocker = World->SpawnActor<AActor>();
    auto* Box = NewObject<UBoxComponent>(Blocker);
    Box->SetBoxExtent(FVector(10.));
    Box->SetWorldLocation(Eye + Rotation.Vector() * 32.);
    Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Box->SetCollisionResponseToAllChannels(ECR_Block);
    Box->RegisterComponent();
    TestFalse(TEXT("Wall blocks interaction"), Registry->Resolve(PC) == Point);
    Blocker->Destroy();
    Object->Destroy();
    TestFalse(TEXT("Point removed"), Registry->Resolve(PC) == Point);
    return true;
}
#endif
