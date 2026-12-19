#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Anomaly/SFVAnomalyComponent.h"
#include "GameFramework/PlayerController.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVAnomalyTest, "SFV.Prototype.Anomaly",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVAnomalyTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    FSFVAbsence Timer;
    TestFalse(TEXT("Transient loss"), Timer.Step(.125f, true, .25f));
    TestFalse(TEXT("Look resets"), Timer.Step(.125f, false, .25f));
    TestFalse(TEXT("Hitch clamped"), Timer.Step(2.f, true, .25f));
    TestTrue(TEXT("Wait until threshold"), Timer.Step(.125f, true, .25f));

    auto* PC = World->GetFirstPlayerController();
    if (!PC) return false;
    FVector Eye;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Eye, Rotation);
    auto* Subject = World->SpawnActor<AActor>();
    auto* Gate = NewObject<USFVAnomalyComponent>(Subject);
    Gate->SafeDistance = 60;
    Gate->SetWorldLocation(Eye + Rotation.Vector() * 90.);
    Gate->RegisterComponent();
    TestFalse(TEXT("Dormant at birth"), Gate->IsComponentTickEnabled());
    TestFalse(TEXT("Visible in front"), Gate->HiddenFrom(PC));
    Gate->SetWorldLocation(Eye - Rotation.Vector() * 40.);
    TestFalse(TEXT("Too close even behind"), Gate->HiddenFrom(PC));
    Gate->SetWorldLocation(Eye - Rotation.Vector() * 90.);
    TestTrue(TEXT("Behind and distant"), Gate->HiddenFrom(PC));
    Gate->Arm();
    TestTrue(TEXT("Story armed"), Gate->IsComponentTickEnabled());
    Gate->ResetObservation(true);
    Gate->Arm();
    TestFalse(TEXT("Cannot rearm spent gate"), Gate->IsComponentTickEnabled());
    Subject->Destroy();
    return true;
}

#endif
