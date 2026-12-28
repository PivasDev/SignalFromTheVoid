#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ScopeExit.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Lab/SFVLabMode.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Power/SFVPowerPanel.h"
#include "Production/Save/SFVRunSave.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVEquipmentTest, "SFV.Production.Equipment",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVEquipmentTest::RunTest(const FString& Parameters)
{
    FString UserDir;
    auto* World = AutomationCommon::GetAnyGameWorld();
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVLabQA"))
        || !FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir) || UserDir.IsEmpty()
        || !World || !World->GetAuthGameMode<ASFVLabMode>())
    {
        AddError(TEXT("Equipment requires the lab, -SFVLabQA and an isolated -UserDir."));
        return false;
    }

    auto* PC = World->GetFirstPlayerController();
    auto* Player = PC ? PC->GetPawn<ASFVExplorer>() : nullptr;
    auto* Saves = World->GetGameInstance()->GetSubsystem<USFVRunSaves>();
    TActorIterator<ASFVDoor> Doors(World);
    TActorIterator<ASFVPowerPanel> Panels(World);
    if (!TestTrue(TEXT("Lab fixtures and player"), Player && Saves && Doors && Panels)) return false;
    auto* Door = *Doors;
    auto* Panel = *Panels;
    const FTransform Fixture(FVector(0, 0, -1000));
    auto* LoadedPanel = World->SpawnActorDeferred<ASFVPowerPanel>(ASFVPowerPanel::StaticClass(), Fixture);
    if (!TestNotNull(TEXT("Panel with authored switch positions"), LoadedPanel)) return false;
    LoadedPanel->State->PersistentId = TEXT("Test.Overloaded");
    for (const FName Key : {FName(TEXT("Main")), FName(TEXT("Comms")), FName(TEXT("Light"))})
        LoadedPanel->State->State.Values.FindChecked(Key) = 1;
    LoadedPanel->FinishSpawning(Fixture);
    TestTrue(TEXT("An overloaded initial panel trips before use and can be isolated"),
        LoadedPanel->IsTripped() && !LoadedPanel->HasLightPower() && !LoadedPanel->HasCommsPower()
        && LoadedPanel->PerformAction(LoadedPanel->Main, PC) && !LoadedPanel->IsMainOn());
    const auto& Disconnected = GetDefault<USFVPowerPanelState>()->State;
    FSFVStateRecord Lit = Disconnected;
    Lit.Values.FindChecked(TEXT("Main")) = 1;
    Lit.Values.FindChecked(TEXT("Light")) = 1;
    Door->SetPowered(true);
    TestTrue(TEXT("Binding replaces the standalone supply"),
        Door->IsPowered() && Door->ConnectLightCircuit(LoadedPanel) && !Door->IsPowered());
    LoadedPanel->State->ApplyRecord(Lit);
    TestTrue(TEXT("Reject a null circuit without disconnecting the live one"),
        !Door->ConnectLightCircuit(nullptr) && Door->IsPowered());
    LoadedPanel->Destroy();
    TestTrue(TEXT("Lost feeder cannot revive standalone power or trap the player"),
        !Door->IsPowered() && !Door->IsActionAvailable(Door->Front) && Door->IsActionAvailable(Door->Rear));
    if (!TestTrue(TEXT("Reconnect the lab circuit"), Door->ConnectLightCircuit(Panel))) return false;

    FSFVStateRecord InitialDoor, InitialPanel;
    if (!TestTrue(TEXT("Stable equipment at entry"), Door->State->Capture(InitialDoor)
        && Panel->State->Capture(InitialPanel))) return false;

    const FName Slot(*FGuid::NewGuid().ToString(EGuidFormats::Digits));
    const FString Base = TEXT("SFV_Production_") + Slot.ToString();
    const FString A = Base + TEXT("_A"), B = Base + TEXT("_B");
    if (!TestTrue(TEXT("Fresh test slot"), !UGameplayStatics::DoesSaveGameExist(A, 0)
        && !UGameplayStatics::DoesSaveGameExist(B, 0))) return false;
    const FTransform OriginalPose = Player->GetActorTransform();
    const FVector OriginalVelocity = Player->GetCharacterMovement()->Velocity;
    const FRotator OriginalView = PC->GetControlRotation();
    auto* Prop = World->SpawnActor<AActor>();
    if (!TestNotNull(TEXT("Obstruction fixture"), Prop)) return false;
    ON_SCOPE_EXIT
    {
        Prop->Destroy();
        Door->State->ApplyRecord(InitialDoor);
        Panel->State->ApplyRecord(InitialPanel);
        Door->State->OnRestored.Broadcast();
        Panel->State->OnRestored.Broadcast();
        Player->SetActorTransform(OriginalPose, false, nullptr, ETeleportType::TeleportPhysics);
        Player->GetCharacterMovement()->Velocity = OriginalVelocity;
        PC->SetControlRotation(OriginalView);
        for (const FString& File : {A, B})
            if (UGameplayStatics::DoesSaveGameExist(File, 0))
                TestTrue(TEXT("Remove test generation"), UGameplayStatics::DeleteGameInSlot(File, 0));
    };

    const auto& Closed = GetDefault<USFVDoorState>()->State;
    Door->State->ApplyRecord(Closed);
    // Apply every part, then deliberately notify the door first. A listener may query the
    // strike before the panel has sent its presentation event, in either power direction.
    Panel->State->ApplyRecord(Lit);
    TestTrue(TEXT("Restored strike is live before the first callback"),
        Panel->HasLightPower() && Door->IsPowered() && Door->IsActionAvailable(Door->Front));
    Door->State->OnRestored.Broadcast();
    TestTrue(TEXT("Door-first restore sees light power"), Door->IsPowered());
    Panel->State->OnRestored.Broadcast();
    Panel->State->ApplyRecord(Disconnected);
    TestTrue(TEXT("Restored strike is off before the first callback"),
        !Panel->HasLightPower() && !Door->IsPowered() && !Door->IsActionAvailable(Door->Front)
        && Door->IsActionAvailable(Door->Rear));
    Door->State->OnRestored.Broadcast();
    TestFalse(TEXT("Door-first restore sees power loss"), Door->IsPowered());
    Panel->State->OnRestored.Broadcast();
    const auto Toggle = [Panel, PC](USFVUsePoint* Point) { return Panel->PerformAction(Point, PC); };
    if (!TestTrue(TEXT("Generation A records a tripped feeder and closed door"),
        Toggle(Panel->Main) && Toggle(Panel->Comms) && Toggle(Panel->Light)
        && Panel->IsTripped() && !Door->IsPowered() && Saves->Write(Slot))) return false;

    const FTransform Hinge = Door->GetActorTransform();
    const FVector InDoorway = Hinge.TransformPosition(FVector(0., 55., 90.));
    const auto PassageBlocked = [Player, Hinge, World]()
    {
        const auto* Capsule = Player->GetCapsuleComponent();
        return World->SweepTestByChannel(Hinge.TransformPosition(FVector(90,55,91)),
            Hinge.TransformPosition(FVector(-90,55,91)), FQuat::Identity, ECC_Pawn,
            Capsule->GetCollisionShape(), FCollisionQueryParams(SCENE_QUERY_STAT(SFVPassage), false, Player));
    };
    TestTrue(TEXT("Closed door stops player capsule"), PassageBlocked());
    TestFalse(TEXT("Refuse to restore a closed leaf over the future player"),
        Door->State->CanRestoreAt(Closed, InDoorway, Player));
    TestFalse(TEXT("No unpowered entry"), Door->PerformAction(Door->Front, PC));
    TestTrue(TEXT("Emergency exit works without power"), Door->PerformAction(Door->Rear, PC) && Door->IsMoving());
    FSFVStateRecord Snapshot;
    TestFalse(TEXT("Moving door cannot be captured"), Door->State->Capture(Snapshot));
    TestFalse(TEXT("Moving door prevents a save"), Saves->Write(Slot));

    // The thin blocker lies exclusively in the middle of the arc. Each tick spans a full swing.
    auto* Blocker = NewObject<UBoxComponent>(Prop);
    Blocker->InitBoxExtent(FVector(1., 1., 60.));
    Blocker->SetWorldLocation(Hinge.TransformPosition(FVector(-50., 50., 105.)));
    Blocker->SetCollisionObjectType(ECC_Pawn);
    Blocker->SetCollisionResponseToAllChannels(ECR_Block);
    Blocker->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Blocker->RegisterComponent();
    Door->Tick(2.f);
    TestTrue(TEXT("Opening stops before crossing the blocker"), Door->IsObstructed() && !Door->IsMoving()
        && Door->GetOpenAngle() > 0.f && Door->GetOpenAngle() < 45.f);
    TestFalse(TEXT("Obstructed door cannot be captured"), Door->State->Capture(Snapshot));
    TestFalse(TEXT("Obstructed door prevents a save"), Saves->Write(Slot));
    TestFalse(TEXT("Failed writes left B unused"), UGameplayStatics::DoesSaveGameExist(B, 0));
    Blocker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    TestTrue(TEXT("Retry from inside"), Door->PerformAction(Door->Rear, PC));
    Door->Tick(2.f);
    TestFalse(TEXT("Open passage has capsule clearance"), PassageBlocked());
    FSFVStateRecord Open;
    if (!TestTrue(TEXT("Generation B records the open door with power restored"),
        Door->IsOpen() && Door->State->Capture(Open) && Toggle(Panel->Main) && Toggle(Panel->Comms)
        && Toggle(Panel->ResetPoint) && Toggle(Panel->Main) && Door->IsPowered() && Saves->Write(Slot))) return false;

    Blocker->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    TestTrue(TEXT("Start closing"), Door->PerformAction(Door->Front, PC));
    Door->Tick(2.f);
    TestTrue(TEXT("Closing stops before crossing the blocker"), Door->IsObstructed() && !Door->IsMoving()
        && Door->GetOpenAngle() > 45.f && Door->GetOpenAngle() < 90.f);
    Blocker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    TestTrue(TEXT("Inside release reverses a blocked close"), Door->PerformAction(Door->Rear, PC));
    Door->Tick(2.f);
    TestTrue(TEXT("Loss of power leaves an open door open"), Toggle(Panel->Main) && !Door->IsPowered() && Door->IsOpen());
    TestTrue(TEXT("Manual close"), Door->PerformAction(Door->Front, PC));
    Door->Tick(2.f);
    TestTrue(TEXT("Closed door relocks"), Door->GetOpenAngle() == 0.f && !Door->IsActionAvailable(Door->Front));
    TestTrue(TEXT("Restoring power releases the closed strike"), Toggle(Panel->Main)
        && Door->IsPowered() && Door->PerformAction(Door->Front, PC));
    Door->Tick(.3f);
    TestTrue(TEXT("Cut power mid-swing"), Door->IsMoving() && Door->GetOpenAngle() > 0.f
        && Toggle(Panel->Main) && !Door->IsPowered());
    Door->Tick(2.f);
    TestTrue(TEXT("A released leaf finishes opening without power"), Door->IsOpen() && !Door->IsPowered());
    TestTrue(TEXT("Close again without power"), Door->PerformAction(Door->Rear, PC));
    Door->Tick(2.f);
    TestTrue(TEXT("Power cut during travel relocks only after closing"),
        Door->GetPhase() == ESFVDoorPhase::Closed && !Door->IsActionAvailable(Door->Front));

    Blocker->SetWorldLocation(Hinge.TransformPosition(FVector(-55., 0., 105.)));
    Blocker->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    TestFalse(TEXT("Refuse an occupied future leaf"), Door->State->CanRestoreAt(Open, Player->GetActorLocation(), Player));
    TestTrue(TEXT("Blocked B falls back to tripped A"), Saves->Read(Slot) && !Door->IsOpen() && !Door->IsPowered()
        && Panel->IsTripped() && Panel->IsMainOn() && Panel->IsCommsOn() && Panel->IsLightOn());
    Blocker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    TestTrue(TEXT("B remains readable after clearance"), Saves->Read(Slot) && Door->IsOpen()
        && Door->IsPowered() && Panel->HasLightPower() && !Panel->IsTripped());

    const FVector Threshold(InDoorway.X, InDoorway.Y, OriginalPose.GetLocation().Z);
    Player->SetActorLocation(Threshold);
    if (!TestTrue(TEXT("Save standing in the open doorway"), Saves->Write(Slot))) return false;
    Player->SetActorLocation(OriginalPose.GetLocation());
    TestTrue(TEXT("Shut the door over the saved position"), Door->PerformAction(Door->Front, PC));
    Door->Tick(2.f);
    TestTrue(TEXT("Door closes before restore"), Door->GetPhase() == ESFVDoorPhase::Closed);
    TestTrue(TEXT("Use the saved leaf position during load"), Saves->Read(Slot) && Door->IsOpen()
        && Player->GetActorLocation().Equals(Threshold, .1));
    TestTrue(TEXT("Restored threshold keeps walking mode"), Player->GetCharacterMovement()->IsMovingOnGround());
    TestTrue(TEXT("Restored threshold supports an immediate save"), Saves->Write(Slot));
    return true;
}

#endif
