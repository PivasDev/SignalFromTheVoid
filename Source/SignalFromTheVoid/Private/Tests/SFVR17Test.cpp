#if WITH_DEV_AUTOMATION_TESTS
#include "AI/SFVWatchman.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Player/SFVCharacter.h"
#include "Signal/SFVReceiverComponent.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVR17SmokeTest, "SFV.R17.Smoke",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSFVR17SmokeTest::RunTest(const FString&)
{
#if WITH_EDITOR
    if (GIsEditor && FApp::IsUnattended() && !GEngine->GetCurrentPlayWorld())
        if (!AutomationOpenMap(TEXT("/Game/SFV/Maps/L_R17"))) return false;
#endif
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* PC = World ? World->GetFirstPlayerController() : nullptr;
    auto* Pawn = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    auto* Radio = PC ? PC->FindComponentByClass<USFVReceiverComponent>() : nullptr;
    if (!Pawn || !Radio || !Radio->IsReady() || !ASFVWatchman::Find(World)) return false;
    const auto Wait = [this](float T, TFunction<void()> Task)
    {
        AddCommand(new FDelayedFunctionLatentCommand(MoveTemp(Task), T));
    };
    const auto Shot = [](const TCHAR* Name)
    {
        if (FApp::CanEverRender()) FScreenshotRequest::RequestScreenshot(Name, false, false);
    };
    const auto Press = [PC,Wait](FKey Key)
    {
        Wait(.15f, [PC,Key]() { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f)); });
        Wait(.18f, [PC,Key]() { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f)); });
    };
    const auto View = [PC,Pawn](FVector At,FVector Target)
    {
        Pawn->SetActorLocation(At);
        PC->SetControlRotation((Target-Pawn->GetPawnViewLocation()).Rotation());
    };
    Wait(2.f, [Shot]() { Shot(TEXT("R17Entry.png")); });
    Wait(.6f,[View]() { View({285,174,93},{449,220,129}); });
    Wait(.9f,[Shot]() { Shot(TEXT("R17Console.png")); });
    Wait(.5f,[View]() { View({329,135,93},{449,160,153}); });
    Press(EKeys::E);
    Wait(.4f,[this,Radio]() { TestTrue(TEXT("Can seal R17"),Radio->GetSession().GetPhase()==ESFVPhase::Record); });
    Wait(.3f,[View]() { View({8,5,93},{442,121,136}); });
    if (Pawn->IsFlashlightOn()) Press(EKeys::F);
    Wait(.85f,[Shot]() { Shot(TEXT("R17Room.png")); });
    Press(EKeys::N);
    Wait(.85f,[Shot,Pawn,this]() {
        TestTrue(TEXT("IR online"),Pawn->IsNightVisionOn());
        Shot(TEXT("R17IR.png"));
    });
    Wait(.6f,[View]() { View({1110,0,93},{1550,0,130}); });
    Wait(.85f,[Shot]() { Shot(TEXT("R17Watch.png")); });
    Wait(.6f,[]() {});
    return true;
}
#endif
