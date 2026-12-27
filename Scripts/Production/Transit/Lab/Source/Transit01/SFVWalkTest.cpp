#include "SFVTransitMode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "NavigationData.h"

void ASFVTransitWalker::Probe()
{
    FCollisionQueryParams Q(SCENE_QUERY_STAT(TransitClearance),false,this);
    auto Check=[this](bool bOk,const TCHAR* What)
    {
        ++Checks;
        if (!bOk)
        {
            ++Errors;
            UE_LOG(LogTemp,Display,TEXT("TRANSIT MISMATCH %s"),What);
        }
    };
    auto Test=[&](FVector A,FVector B,float HH,bool bBlocked,const TCHAR* Expected=nullptr)
    {
        FHitResult Hit;
        const bool bHit=HH>0 ? GetWorld()->SweepSingleByChannel(Hit,A,B,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,HH),Q)
            :GetWorld()->LineTraceSingleByChannel(Hit,A,B,ECC_Visibility,Q);
        const auto* C=Cast<UStaticMeshComponent>(Hit.GetComponent());
        const FString Name=C?GetNameSafe(C->GetStaticMesh()):TEXT("-");
        const bool bOK=bHit==bBlocked && (!Expected || Name==Expected);
        Check(bOK,TEXT("test ray or capsule"));
        if (!bOK || Expected)
            UE_LOG(LogTemp,Display,TEXT("TRANSIT %s HH=%.0f from %s to %s expected=%d got=%s at %s"),
                bOK?TEXT("PASS"):TEXT("FAIL"),HH,*A.ToString(),*B.ToString(),bBlocked,*Name,*Hit.ImpactPoint.ToString());
    };
    Check(FMath::IsNearlyEqual(GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),88.f),TEXT("standing capsule"));
    Check(FMath::IsNearlyEqual(GetCapsuleComponent()->GetScaledCapsuleRadius(),34.f),TEXT("player radius"));
    Check(FMath::Abs(Eye->GetComponentLocation().Z-160)<.5,TEXT("standing eye"));
    Check(!GetWorld()->OverlapBlockingTestByChannel({160,0,94},FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(90,90),Q),TEXT("spawn ring"));
    for (float HH : {88.f,56.f,0.f})
    {
        const double Z=HH>0?HH+4.5:160.;
        for (double Y : {-23.,0.,23.})
        {
            Test({95,Y,Z},{1680,Y,Z},HH,false);
            Test({1680,Y,Z},{95,Y,Z},HH,false);
        }
        for (double X : {880.,900.,924.})
        {
            Test({X,60,Z},{X,423,Z},HH,false);
            Test({X,423,Z},{X,60,Z},HH,false);
        }
        Test({160,-100,Z},{-18,-100,Z},HH,true,TEXT("SM_Leaf"));
        Test({1680,-100,Z},{1820,-100,Z},HH,true,TEXT("SM_Leaf"));
        Test({1300,0,Z},{1300,-240,Z},HH,true,TEXT("SM_Leaf"));
        Test({310,-110,Z},{310,-241,Z},HH,true,TEXT("SM_Wall180"));
        Test({1702,10,Z},{1702,-270,Z},HH,true,TEXT("SM_Wall180"));
        Test({512,40,Z},{512,332,Z},HH,true);
        Test({706,321,Z},{706,42,Z},HH,true);
        Test({1020,0,Z},{1020,204,Z},HH,true,TEXT("SM_Column"));
        Test({1290,95,Z},{1470,95,Z},HH,true);
        Test({125,0,Z},{125,0,357},HH,true,TEXT("SM_Ceiling"));
    }
    for (double X:{500.,700.})
    {
        Test({X,85,160},{X,340,160},0,true,TEXT("SM_Pane"));
        Test({X,340,159},{X,85,159},0,true,TEXT("SM_Pane"));
        Test({X,92,160},{X,332,160},34,true,TEXT("SM_Pane"));
    }
    Test({680,15,94},{680,-160,94},88,true,TEXT("SM_Rail"));
    Test({1099,36,132},{1099,223,132},0,true,TEXT("SM_FeedBox"));
    Test({1390,0,207},{1390,0,261},0,true,TEXT("SM_Jamb"));
    for (int X=70;X<=1730;X+=5)
    {
        for (double Side:{-28.,0.,28.})
        {
            FHitResult Hit;
            const bool bLand=GetWorld()->LineTraceSingleByChannel(Hit,{double(X),Side,45},{double(X),Side,-10},ECC_Visibility,Q);
            const bool bGood=bLand && Hit.ImpactPoint.Z>=-.05 && Hit.ImpactPoint.Z<=1.85;
            if (!bGood) UE_LOG(LogTemp,Display,TEXT("TRANSIT floor issue at %d %.2f result %d %s %s"),X,Side,bLand,*Hit.ImpactPoint.ToString(),*GetNameSafe(Hit.GetActor()));
            Check(bGood,TEXT("continuous floor"));
        }
    }
    for (int Y=-125;Y<505;Y+=4)
    {
        FHitResult Hit;
        const bool bLand=GetWorld()->LineTraceSingleByChannel(Hit,{902,double(Y),40},{902,double(Y),-12},ECC_Visibility,Q);
        Check(bLand && Hit.ImpactPoint.Z>=-.05 && Hit.ImpactPoint.Z<=1.85,TEXT("branch floor"));
    }
    // A 110 x 215 cm gauge above the 1.8 cm sill, with a small clearance at the far jamb.
    for (const bool bBranch:{false,true})
    {
        FHitResult Hit;
        const FVector D=bBranch ? FVector(0,70,0) : FVector(70,0,0);
        const FVector Center=bBranch ? FVector(905.8,200,109.5) : FVector(1400,0,109.5);
        const bool bHit=GetWorld()->SweepSingleByChannel(Hit,Center-D,Center+D,FQuat::Identity,ECC_Pawn,
            FCollisionShape::MakeBox(bBranch? FVector(55,1,107.5):FVector(1,55,107.5)),Q);
        Check(!bHit,TEXT("110x215 gauge"));
    }
    UE_LOG(LogTemp,Display,TEXT("TRANSIT initial checks %d errors %d standing Z %.3f"),Checks,Errors,Eye->GetComponentLocation().Z);
}

static bool NavPass(ASFVTransitWalker* Walker,FVector A,FVector B,bool bExpected)
{
    UNavigationPath* P=UNavigationSystemV1::FindPathToLocationSynchronously(Walker,A,B);
    const bool Valid=P && P->IsValid() && !P->IsPartial();
    UE_LOG(LogTemp,Display,TEXT("TRANSIT Recast expected=%d connected=%d points=%d A=%s B=%s"),
        bExpected,Valid,P?P->PathPoints.Num():0,*A.ToString(),*B.ToString());
    return Valid==bExpected;
}

void ASFVTransitWalker::WalkTest()
{
    const double Now=FPlatformTime::Seconds();
    if (Count++==0) Start=Now;
    // PIE can begin with copied but empty editor tiles. Build the test world once,
    // then wait for a projected point so an asynchronous build never counts as a blocked door.
    if (Count==5 && GetWorld()->WorldType==EWorldType::PIE)
        if (auto* NS=FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld())) NS->Build();
    if (Count<10 || (Step<=0 && Now-Start<.85)) return;
    const FVector Corridor(900,50,3), Room(900,420,3);
    if (Step<=0)
    {
        if (Now-Start<7.)
        {
            if (UNavigationSystemV1::IsNavigationBeingBuiltOrLocked(this)) return;
            auto* NS=FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
            FNavLocation Surface;
            if (!NS || !NS->ProjectPointToNavigation(Corridor,Surface)) return;
        }
        FCollisionQueryParams Q(SCENE_QUERY_STAT(TransitDoor),false,this);
        auto Expect=[this](bool OK)
        {
            ++Checks;
            if (!OK) ++Errors;
        };
        if (!Step)
        {
            Probe();
            UNavigationSystemV1* NS=FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
            ANavigationData* Nav=NS?NS->GetDefaultNavDataInstance(FNavigationSystem::DontCreate):nullptr;
            if (Nav)
            {
                const FNavDataConfig& Config=Nav->GetConfig();
                UE_LOG(LogTemp,Display,TEXT("TRANSIT Recast agent %.1f x %.1f"),Config.AgentRadius,Config.AgentHeight);
                Expect(Config.AgentRadius==34.f && Config.AgentHeight==176.f);
            }
            Expect(Nav!=nullptr);
            Expect(NavPass(this,{127,0,3},{1666,0,3},true));
            Expect(NavPass(this,{1666,0,3},{127,0,3},true));
            Expect(NavPass(this,Corridor,Room,true));
            Expect(NavPass(this,Room,Corridor,true));
            Hinge(0);
            Step=-1;
        }
        else if (Step==-1)
        {
            for (const double Sign:{1.,-1.})
            {
                const FVector P(900,200,94);
                const FVector D(0,120*Sign,0);
                FHitResult H;
                Expect(GetWorld()->SweepSingleByChannel(H,P-D,P+D,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,88),Q));
                Expect(GetWorld()->LineTraceSingleByChannel(H,P-D,P+D,ECC_Visibility,Q));
            }
            Expect(NavPass(this,Corridor,Room,false));
            Expect(NavPass(this,Corridor,{1666,0,3},true));
            Hinge(90);
            Step=-2;
        }
        else
        {
            Expect(NavPass(this,Corridor,Room,true));
            Step=1;
        }
        Start=Now;
        return;
    }
    struct FLeg { double X,Y; bool bLow=false; };
    static const FLeg Legs[]={
        {1660,0},{1230,0},{903,0},{903,420},{512,414},{510,291},{696,276},
        {905,378,true},{905,28,true},{1190,0,true},{1650,0,true},{1230,0},
        {920,-18},{541,-19},{275,0},{160,0}
    };
    const auto& Leg=Legs[Step-1];
    if (Leg.bLow) Crouch(); else UnCrouch();
    FVector D=FVector(Leg.X,Leg.Y,0)-GetActorLocation();
    D.Z=0;
    if (D.Size2D()<7 || Now-Start>12.)
    {
        ++Checks;
        const bool OK=D.Size2D()<7 && GetCharacterMovement()->IsMovingOnGround() && bIsCrouched==Leg.bLow
            && FMath::Abs(Eye->GetComponentLocation().Z-(Leg.bLow?100.:160.))<.9;
        if (!OK) ++Errors;
        UE_LOG(LogTemp,Display,TEXT("TRANSIT leg %d %s eye %s crouch=%d power=%d"),Step,OK?TEXT("PASS"):TEXT("FAIL"),
            *Eye->GetComponentLocation().ToString(),bIsCrouched,bReserve);
        Start=Now;
        if (Step==7 || Step==12) SetSupply(!bReserve);
        if (++Step>UE_ARRAY_COUNT(Legs) || !OK)
        {
            UE_LOG(LogTemp,Display,TEXT("TRANSIT route %s checks=%d errors=%d PIE=%d"),Errors?TEXT("FAIL"):TEXT("PASS"),Checks,Errors,GetWorld()->WorldType==EWorldType::PIE);
            bDone=true;
            if (GetWorld()->WorldType!=EWorldType::PIE) FPlatformMisc::RequestExit(false);
        }
        return;
    }
    GetController()->SetControlRotation(D.Rotation());
    AddMovementInput(D.GetSafeNormal());
}
