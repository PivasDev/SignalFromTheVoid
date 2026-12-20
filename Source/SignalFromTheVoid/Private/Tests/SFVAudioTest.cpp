#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "AI/SFVEnemyComponent.h"
#include "Audio/SFVAudioSubsystem.h"
#include "GameFramework/PlayerController.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVAudioTest, "SFV.Prototype.Audio",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVAudioTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* Sound = World->GetSubsystem<USFVAudioSubsystem>();
    auto* NPC = World->SpawnActor<AActor>();
    auto* Root = NewObject<USceneComponent>(NPC);
    NPC->SetRootComponent(Root);
    Root->RegisterComponent();
    auto* Brain = NewObject<USFVEnemyComponent>(NPC);
    Brain->RegisterComponent();
    const FVector Point(10, 0, 0);
    FSFVSoundEvent Event;
    Event.Key = FName(*FGuid::NewGuid().ToString());
    Event.Caption = NSLOCTEXT("SFVTests", "Radio", "Радиосигнал");
    Event.CaptionSeconds = .01f;
    Event.bPersonal = true;
    Event.NoiseLevel = 1.f;
    Event.Gain = 0.f;
    TestTrue(TEXT("Personal cue accepted without device"), Sound->Emit(Event, Point, nullptr));
    TestTrue(TEXT("Private radio does not alert AI"), Brain->Intent == ESFVIntent::Duty);
    TestTrue(TEXT("Caption for private cue"), Event.Caption.EqualTo(Sound->CurrentCaption()));
    Event.bPersonal = false;
    Event.Cooldown = 1.f;
    Event.Caption = NSLOCTEXT("SFVTests", "Click", "Щелчок реле");
    TestTrue(TEXT("Physical cue accepted"), Sound->Emit(Event, Point, nullptr));
    TestTrue(TEXT("Silent device still alerts guard"), Brain->Intent == ESFVIntent::Investigate && Brain->Destination == Point);
    TestTrue(TEXT("World caption"), Event.Caption.EqualTo(Sound->CurrentCaption()));
    TestFalse(TEXT("Cooldown rejects duplicate"), Sound->Emit(Event, 2. * Point, nullptr));
    TestTrue(TEXT("No duplicate stimulus"), Brain->Destination == Point);
    NPC->Destroy();
    return true;
}

#endif
