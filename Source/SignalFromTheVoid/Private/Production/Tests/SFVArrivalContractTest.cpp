#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Interaction/SFVUsePoint.h"
#include "Misc/AutomationTest.h"
#include "Misc/ScopeExit.h"
#include "Production/Tests/SFVLabTestWorld.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVArrivalContractTest, "SFV.Production.ArrivalContract",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSFVArrivalContractTest::RunTest(const FString& Parameters)
{
    return SFVLabTest::QueueContract(*this, [this](UWorld* World)
    {
        auto* PC = Cast<ASFVOperator>(World->GetFirstPlayerController());
        auto* Player = PC ? PC->GetPawn<ASFVExplorer>() : nullptr;
        auto* Use = World->GetSubsystem<USFVInteractionSubsystem>();
        if (!TestTrue(TEXT("Production view and targeting"), Player && Use && !PC->IsHoldingUse())) return;
        const FTransform Original = Player->GetActorTransform();
        const FRotator View = PC->GetControlRotation();
        const FVector Velocity = Player->GetCharacterMovement()->Velocity;
        auto* Geometry = World->SpawnActor<AActor>();
        auto* Controls = World->SpawnActor<AActor>();
        ON_SCOPE_EXIT
        {
            if (Geometry) Geometry->Destroy();
            if (Controls) Controls->Destroy();
            Player->SetActorTransform(Original, false, nullptr, ETeleportType::TeleportPhysics);
            Player->GetCharacterMovement()->Velocity = Velocity;
            PC->SetControlRotation(View);
            PC->UpdateCameraManager(0.f);
        };
        if (!TestTrue(TEXT("Separate owners for occluders and prompts"), Geometry && Controls)) return;

        // Arrival 6166d91, ArtSource/Production/Arrival/{Layout,Modules}.json. Only axial hulls
        // and fixed socket positions, translated away from Lab. No imported meshes or scripted drive.
        const FVector Origin(0, 4000, 0);
        const auto Box = [Geometry, Origin](FVector Center, FVector Size)
        {
            auto* Hull = NewObject<UBoxComponent>(Geometry);
            Hull->InitBoxExtent(Size * .5);
            Hull->SetWorldLocation(Origin + Center);
            Hull->SetCollisionObjectType(ECC_WorldDynamic);
            Hull->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            Hull->SetCollisionResponseToAllChannels(ECR_Block);
            Hull->SetGenerateOverlapEvents(false);
            Hull->SetCanEverAffectNavigation(false);
            Hull->RegisterComponent();
            return Hull;
        };
        const auto* Capsule = Player->GetCapsuleComponent();
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(SFVArrival), false, Player);
        const FCollisionResponseParams Response(Capsule->GetCollisionResponseToChannels());
        const auto Lane = [&](double From, double To, double Y, bool bBlocked, bool bHidden)
        {
            const auto Point = [Origin, Y](double X, double Z) { return Origin + FVector(X, Y, Z); };
            const FString Id = FString::Printf(TEXT("Arrival X%.0f to %.0f at Y%.0f"), From, To, Y);
            TestEqual(Id + TEXT(" capsule blocked"), World->SweepTestByChannel(Point(From, 93), Point(To, 93),
                FQuat::Identity, ECC_Pawn, Capsule->GetCollisionShape(), Query, Response), bBlocked);
            TestEqual(Id + TEXT(" eye blocked"),
                World->LineTraceTestByChannel(Point(From, 160), Point(To, 160), ECC_Visibility, Query), bHidden);
        };
        for (double Y : {-65., 65.})
            for (double X : {181., 210.}) Box({X,Y,110}, {10.4,10,220});
        Box({195,0,259}, {30,120,78});
        Box({195,0,.57}, {34,124,1.14});
        auto* Left = Box({195,-30.5,111}, {8.8,61,219});
        auto* Right = Box({195,30.5,111}, {8.8,61,219});
        auto* Bar = Box({777,0,67}, {5,127,39});
        Lane(90, 300, 0, true, true);
        Lane(660, 890, 0, true, false);
        Left->AddWorldOffset(FVector(0, -63, 0));
        Right->AddWorldOffset(FVector(0, 63, 0));
        Bar->AddWorldOffset(FVector(0, 130, 0));
        for (double Y : {-20., 0., 20.})
        {
            Lane(90, 890, Y, false, false);
            Lane(890, 90, Y, false, false);
        }
        Lane(90, 300, 30, true, false);

        struct FTarget
        {
            const TCHAR* Id;
            FVector At;
            FVector Eye;
            USFVUsePoint* Point = nullptr;
        };
        FTarget Targets[] = {
            {TEXT("Ch01.Lift.Doors"), {157,108,131}, {47,108,160}},
            {TEXT("Ch01.Lift.Stop"), {153,108,101}, {43,108,160}},
            {TEXT("Ch01.Lift.Intercom"), {766.51,-112,127}, {656.51,-112,160}},
            {TEXT("Ch01.Reception.Latch"), {759.91,102,121}, {649.91,102,160}}
        };
        // Register the two neighbouring lift buttons together. The correct one must win by aim.
        for (auto& Target : Targets)
        {
            Target.Point = NewObject<USFVUsePoint>(Controls);
            Target.Point->SetWorldLocationAndRotation(Origin + Target.At, FRotator(0, 180, 0));
            Target.Point->Reach = 200.f;
            Target.Point->MinCosine = .97f;
            Target.Point->bTwoSided = false;
            Target.Point->RegisterComponent();
        }
        const auto Aim = [PC, Player, Use, Origin](FVector Eye, FVector At)
        {
            const auto Look = (At - Eye).Rotation();
            Player->SetActorLocationAndRotation(Origin + Eye - FVector(0, 0, 72), FRotator(0, Look.Yaw, 0),
                false, nullptr, ETeleportType::TeleportPhysics);
            PC->SetControlRotation(Look);
            PC->UpdateCameraManager(0.f);
            return Use->Resolve(PC);
        };
        auto* Glass = Box({0,0,0}, {2,48,100});
        Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        for (const auto& Target : Targets)
        {
            const FString Id(Target.Id);
            TestTrue(Id + TEXT(" resolves from the authored eye"), Aim(Target.Eye, Target.At) == Target.Point);
            FVector ActualEye;
            FRotator ActualView;
            PC->GetPlayerViewPoint(ActualEye, ActualView);
            TestTrue(Id + TEXT(" camera height"), ActualEye.Equals(Origin + Target.Eye, .1));
            Glass->SetWorldLocation(Origin + (Target.Eye + Target.At) * .5);
            Glass->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            TestNull(Id + TEXT(" separate glass blocks interaction"), Use->Resolve(PC));
            Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            TestTrue(Id + TEXT(" same ray after removal"), Use->Resolve(PC) == Target.Point);
            TestNull(Id + TEXT(" beyond reach"), Aim(Target.Eye - FVector(110, 0, 0), Target.At));
            TestNull(Id + TEXT(" rear side"), Aim(Target.Eye + FVector(220, 0, 0), Target.At));
            UE_LOG(LogTemp, Display, TEXT("SFV_ARRIVAL id=%s distance_cm=%.2f pitch=%.2f"), Target.Id,
                FVector::Distance(Target.Eye, Target.At), (Target.At - Target.Eye).Rotation().Pitch);
        }
    });
}

#endif
