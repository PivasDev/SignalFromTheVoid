#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Signal/SFVSignalField.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVSignalFieldTest, "SFV.Prototype.SignalField",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVSignalFieldTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* Field = World->GetSubsystem<USFVSignalField>();
    auto* Object = World->SpawnActor<AActor>();
    auto* A = NewObject<USFVSignalEmitter>(Object);
    A->SourceId = TEXT("TestA");
    A->Payload = TEXT("Sample");
    A->Frequency = 922;
    A->Range = 400;
    A->SetWorldLocation({0, 100, 0});
    A->RegisterComponent();
    auto* B = NewObject<USFVSignalEmitter>(Object);
    B->SourceId = TEXT("TestB");
    B->Frequency = A->Frequency;
    B->Range = A->Range;
    B->SetWorldLocation({-200, 0, 0});
    B->RegisterComponent();
    const auto Read = [Field]() { return Field->Scan(FVector::ZeroVector, 0.f, 922); };
    const auto Recorded = Read();
    TestTrue(TEXT("Strongest independent signal"), Recorded.SourceId == A->SourceId);
    TestEqual(TEXT("Right bearing"), Recorded.Bearing, 90.f);
    TestTrue(TEXT("Off channel"), Field->Scan(FVector::ZeroVector, 0.f, 921).SourceId.IsNone());
    TestTrue(TEXT("Out of range"), Field->Scan({0, 1000, 0}, 0.f, 922).SourceId.IsNone());
    B->Power = 2;
    TestTrue(TEXT("Higher powered competitor"), Read().SourceId == B->SourceId);
    B->bTransmitting = false;
    A->Payload = TEXT("Changed");
    TestTrue(TEXT("Power off and snapshot independent"), Read().SourceId == A->SourceId && Recorded.Payload != Read().Payload);
    Object->Destroy();
    TestTrue(TEXT("No ghost emitter"), Read().SourceId.IsNone());
    return true;
}

#endif
