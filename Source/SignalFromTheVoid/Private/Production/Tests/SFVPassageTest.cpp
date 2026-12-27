#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ScopeExit.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Lab/SFVLabMode.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVPassageTest, "SFV.Production.Passage",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVPassageTest::RunTest(const FString& Parameters)
{
    FString UserDir;
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* Lab = World ? World->GetAuthGameMode<ASFVLabMode>() : nullptr;
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVLabQA"))
        || !FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir) || UserDir.IsEmpty() || !Lab)
    {
        AddError(TEXT("Passage requires the lab, -SFVLabQA and an isolated -UserDir."));
        return false;
    }

    auto* PC = Cast<ASFVOperator>(World->GetFirstPlayerController());
    auto* Player = PC ? PC->GetPawn<ASFVExplorer>() : nullptr;
    auto* Run = World->GetGameState<ASFVRunState>();
    if (!TestTrue(TEXT("Production controls"), Player && Run && Lab->Door)) return false;
    const auto* Move = Player->GetCharacterMovement();
    const auto* Capsule = Player->GetCapsuleComponent();
    TestTrue(TEXT("No movement lock in play"), Run->Phase == ESFVRunPhase::Playing
        && !PC->IsMoveInputIgnored() && Move->IsMovingOnGround() && Move->MaxWalkSpeed > 0.f);
    TestTrue(TEXT("Standing profile"), Capsule->GetScaledCapsuleRadius() == 34.f
        && Capsule->GetScaledCapsuleHalfHeight() == 88.f && Capsule->IsQueryCollisionEnabled()
        && Capsule->GetCollisionObjectType() == ECC_Pawn
        && Capsule->GetCollisionResponseToChannel(ECC_WorldStatic) == ECR_Block
        && Capsule->GetCollisionResponseToChannel(ECC_WorldDynamic) == ECR_Block);
    TestTrue(TEXT("Step and slope"), Move->MaxStepHeight == 45.f
        && FMath::IsNearlyEqual(Move->GetWalkableFloorZ(), .71f, UE_KINDA_SMALL_NUMBER));
    TestTrue(TEXT("Front interaction requires a clear view within reach"), Lab->Door->Front->Reach == 200.f
        && FMath::IsNearlyEqual(Lab->Door->Front->MinCosine, .97f) && !Lab->Door->Front->bTwoSided);
    UE_LOG(LogTemp, Display, TEXT("SFV_PASSAGE radius=%.1f half_height=%.1f step=%.1f slope=%.2f profile=%s"),
        Capsule->GetScaledCapsuleRadius(), Capsule->GetScaledCapsuleHalfHeight(), Move->MaxStepHeight,
        Move->GetWalkableFloorAngle(), *Capsule->GetCollisionProfileName().ToString());

    // Reconstruct only the axial probes from PostAudit.cpp, translated clear of the lab.
    auto* Fixture = World->SpawnActor<AActor>();
    if (!TestNotNull(TEXT("Temporary passage"), Fixture)) return false;
    ON_SCOPE_EXIT { Fixture->Destroy(); };
    const FVector Offset(0., 2000., 0.);
    const auto Box = [Fixture, Offset](FVector Center, FVector Size)
    {
        auto* Part = NewObject<UBoxComponent>(Fixture);
        Part->InitBoxExtent(Size * .5);
        Part->SetWorldLocation(Offset + Center);
        Part->SetCollisionObjectType(ECC_WorldStatic);
        Part->SetCollisionResponseToAllChannels(ECR_Block);
        Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->RegisterComponent();
        return Part;
    };
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(SFVPassageProbe), false, Player);
    const FCollisionResponseParams Response(Capsule->GetCollisionResponseToChannels());
    const auto Probe = [&](double From, double To, double Y, bool bPawn, bool bSight)
    {
        const auto Point = [Offset, Y](double X) { return Offset + FVector(X, Y, 93.); };
        const FString Lane = FString::Printf(TEXT("X %.0f to %.0f at Y %.0f"), From, To, Y);
        TestEqual(Lane + TEXT(" capsule blocked"), World->SweepTestByChannel(Point(From), Point(To),
            FQuat::Identity, Capsule->GetCollisionObjectType(), Capsule->GetCollisionShape(), Query, Response), bPawn);
        TestEqual(Lane + TEXT(" visibility blocked"),
            World->LineTraceTestByChannel(Point(From), Point(To), ECC_Visibility, Query), bSight);
    };

    // Legacy Returns UCX across the two axial routes, c18d6c3.
    auto* NearStop = Box({707,0,112}, {6,135,224});
    auto* FarStop = Box({1425,0,115}, {4,125,230});
    Probe(790, 660, 0, true, true);
    Probe(790, 1780, 0, true, true);
    NearStop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    FarStop->SetCollisionEnabled(ECollisionEnabled::NoCollision);

    // Fitted liner, header and actual closed ends from 1b21bed, dimensions in cm.
    for (double X : {800., 1400.})
    {
        for (double Y : {-60.8, 60.8}) Box({X,Y,110}, {26,1.6,220});
        Box({X,0,223}, {26,140,6});
    }
    for (double X : {599., 1857.}) Box({X,0,115}, {16,154,230});
    for (double Y : {-20., 0., 20.})
    {
        Probe(660, 1780, Y, false, false);
        Probe(1780, 660, Y, false, false);
    }
    Probe(660, 1780, 30, true, false);
    Probe(660, 550, 0, true, true);
    Probe(1780, 1910, 0, true, true);
    Box({800,130,160}, {20,60,320});
    Probe(700, 900, 130, true, true);
    return true;
}

#endif
