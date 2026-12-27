#include "SFVArrivalMode.h"
#include "SFVUsePoint.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Engine/Light.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"

void ASFVArrivalWalker::WalkTest()
{
    auto* PC=CastChecked<APlayerController>(GetController());
    UWorld* World=GetWorld();
    const double Time=World->GetTimeSeconds();
    FCollisionQueryParams Q(SCENE_QUERY_STAT(ArrivalProbe),false,this);
    auto Test=[&](bool OK,const TCHAR* What)
    {
        ++Checks;
        if (!OK)
        {
            ++Errors;
            UE_LOG(LogTemp,Error,TEXT("ARRIVAL MISMATCH step=%d %s"),Step,What);
        }
    };
    auto Ray=[&](FVector A,FVector B){return World->LineTraceTestByChannel(A,B,ECC_Visibility,Q);};
    auto Blocked=[&](FVector A,FVector B,double H)
    {
        return World->SweepTestByChannel(A,B,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,H),Q);
    };
    auto Nav=[&](int Dest)
    {
        auto* Path=UNavigationSystemV1::FindPathToLocationSynchronously(this,{0,0,5},{double(Dest),0,5});
        return Path && Path->IsValid() && !Path->IsPartial();
    };
    auto Next=[&](){++Step;Start=Time;};
    auto Aim=[&](FVector P,USFVUsePoint* Point){Look(P,Point->GetComponentLocation());Next();};
    auto Press=[&](USFVUsePoint* P)
    {
        auto* Found=World->GetSubsystem<USFVInteractionSubsystem>()->Resolve(PC);
        Test(Found==P,TEXT("focus from player camera"));
        auto* Owner=Found?Cast<ISFVAction>(Found->GetOwner()):nullptr;
        Test(Owner && Owner->IsActionAvailable(Found) && Owner->ActionHoldSeconds(Found)==0
            && !Owner->ActionHint(Found).IsEmpty() && Owner->PerformAction(Found,PC),TEXT("ISFVAction"));
        Next();
    };
    if (!Count++) Start=Time;
    if (Count==5 && World->WorldType==EWorldType::PIE)
        if (auto* NS=FNavigationSystem::GetCurrent<UNavigationSystemV1>(World)) NS->Build();
    auto Travel=[this](FName K)
    {
        return FVector::Dist(Machine->Rest.FindChecked(K).GetLocation(),Machine->Parts.FindChecked(K)->GetActorLocation());
    };
    const double Dt=Time-Start;
    if (Step<13 && Dt<(Step?.23:2.)) return;
    switch(Step)
    {
    case 0:
        Test(FVector::Dist2D(GetActorLocation(),FVector::ZeroVector)<1 && FMath::Abs(Eye->GetComponentLocation().Z-160)<.5,TEXT("Lift start"));
        Test(!World->OverlapBlockingTestByChannel({0,0,94},FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(90,90),Q),TEXT("spawn circle"));
        for (double Y:{-23.,0.,23.})
        {
            Test(Ray({0,Y,160},{435,Y,160}),TEXT("closed sight"));
            Test(Blocked({0,Y,92},{400,Y,92},88),TEXT("closed cabin"));
        }
        Test(Nav(105),TEXT("cabin nav built"));
        Test(!Nav(451),TEXT("closed lift nav"));
        for (int L:{0,1,2})
        {
            SetSupply(L);
            int N=0;
            for (TActorIterator<ALight> It(World);It;++It)
            {
                bool On=It->GetLightComponent()->IsVisible();
                Test(On==(L!=2 && (It->ActorHasTag(L?"Night":"Day") || It->ActorHasTag("Line"))),TEXT("power circuit"));
                N+=On;
            }
            Test(L==2?N==0:N>0,TEXT("supply"));
            UE_LOG(LogTemp,Display,TEXT("ARRIVAL supply %d live=%d"),L,N);
        }
        SetSupply(0);
        Aim({52,107,160},Machine->Open);return;
    case 1:Press(Machine->Open);Test(FMath::Abs(Travel("LiftKey")-.9)<.01,TEXT("key stroke"));return;
    case 2:Aim({52,107,160},Machine->Stop);return;
    case 3:Press(Machine->Stop);Phase=Machine->Opening;return;
    case 4:
        Test(Machine->bStopped && Phase>0 && Phase<1 && Machine->Opening==Phase,TEXT("stop and retain"));
        Test(FMath::Abs(Travel("LiftMushroom")-1.8)<.01,TEXT("stop depressed"));
        Test(!Machine->IsActionAvailable(Machine->Open),TEXT("stop prevents drive"));
        Press(Machine->Stop);return;
    case 5:
        if (Dt<2.) return;
        Test(Travel("LiftMushroom")<.01 && Travel("LiftKey")<.01,TEXT("buttons returned"));
        Test(FMath::Abs(Travel("LiftLeft")-63)<.01 && FMath::Abs(Travel("LiftRight")-63)<.01,TEXT("door travel"));
        Test(Machine->Opening==1 && Nav(475),TEXT("reopened nav"));
        Test(!Nav(980) && Blocked({598,0,92},{920,0,92},88),TEXT("closed barrier"));
        Test(Ray({597,0,82},{919,0,82}),TEXT("barrier visibility"));
        Test(!Ray({0,0,160},{3390,0,160}),TEXT("first reveal"));
        Test(Ray({700,0,156},{700,-450,156}) && Ray({700,-450,156},{700,0,156}),TEXT("window"));
        Test(Blocked({700,0,92},{700,-450,92},88),TEXT("glass capsule"));
        for (double X:{900.,1100.})
        {
            Test(Ray({X,-171,151},{X,-364,151}),TEXT("checkpoint inner pane"));
            Test(Ray({X,-364,151},{X,-171,151}),TEXT("checkpoint outer pane"));
        }
        Test(Ray({0,0,110},{0,-305,110}),TEXT("cabin side"));
        Test(Blocked({420,0,92},{420,254,92},88),TEXT("cart"));
        Look({196,0,160},{555,0,160});Next();return;
    case 6:
        Test(Machine->Occupied() && !Machine->PerformAction(Machine->Open,PC),TEXT("threshold guard"));
        Machine->bWantOpen=false;
        Next();return;
    case 7:
        Test(Machine->Opening==1 && Machine->bWantOpen,TEXT("safety reopen"));
        Aim({641,-112,160},Machine->Radio);return;
    case 8:Press(Machine->Radio);return;
    case 9:
        Test(Machine->Call>0 && Travel("RadioKey")>1.19 && Machine->Parts.FindChecked("RadioNeedle")->GetActorRotation().Roll<30,TEXT("line test"));
        Aim({627,103,160},Machine->Latch);return;
    case 10:Press(Machine->Latch);return;
    case 11:
        if (Dt<3.35) return;
        Test(Machine->Release==1 && !Machine->IsActionAvailable(Machine->Latch),TEXT("bolt withdrawn"));
        Test(Travel("RadioKey")<.01 && FMath::Abs(Travel("LatchRod")-11)<.01 && FMath::Abs(Travel("LandingBar")-130)<.01,TEXT("latch, gate and radio"));
        Test(Nav(1050),TEXT("full nav"));
        for (double X : {195.,800.})
        {
            const FVector P(X,0,109.5), D(64,0,0);
            Test(!World->SweepTestByChannel(P-D,P+D,FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeBox(FVector(1,55,107.5)),Q),TEXT("110 x 215 clear"));
        }
        for (double Y:{-23.,0.,23.})
        {
            for (double H:{88.,56.})
            {
                FVector A(0,Y,H+5),B(1290,Y,H+5);
                Test(!Blocked(A,B,H) && !Blocked(B,A,H),TEXT("two clear openings"));
            }
            for (int X=-10;X<=1360;X+=5)
            {
                FHitResult Hit;
                bool OK=World->LineTraceSingleByChannel(Hit,{double(X),Y,20},{double(X),Y,-20},ECC_Visibility,Q)
                    && Hit.ImpactPoint.Z>=-.05 && Hit.ImpactPoint.Z<=3;
                if (!OK) UE_LOG(LogTemp,Display,TEXT("ARRIVAL floor %.1f %.1f at %s"),double(X),Y,*Hit.ImpactPoint.ToString());
                Test(OK,TEXT("floor continuity"));
            }
        }
        Look({0,0,160},{800,0,160});Next();return;
    case 12:Next();return;
    default:break;
    }
    struct FLeg { double X,Y; bool Low=false; };
    static const FLeg Legs[]={{320,0},{582,-12},{918,0},{1170,-9},{610,0,true},{344,0,true},{0,0,true},{-77,0}};
    const auto& Leg=Legs[Step-13];
    if (Leg.Low) Crouch(); else UnCrouch();
    FVector D=FVector(Leg.X,Leg.Y,0)-GetActorLocation();
    D.Z=0;
    if (D.Size2D()<7 || Dt>7)
    {
        const bool OK=D.Size2D()<7 && GetCharacterMovement()->IsMovingOnGround() && bIsCrouched==Leg.Low &&
            FMath::Abs(Eye->GetComponentLocation().Z-(Leg.Low?100.:160.))<.9;
        Test(OK,TEXT("CharacterMovement"));
        UE_LOG(LogTemp,Display,TEXT("ARRIVAL leg %d %s eye %s power=%d"),Step-12,OK?TEXT("PASS"):TEXT("FAIL"),*Eye->GetComponentLocation().ToString(),Power);
        if (Step==16) SetSupply(1);
        if (Step==18) SetSupply(2);
        Next();
        if (Step>=13+UE_ARRAY_COUNT(Legs) || !OK)
        {
            UE_LOG(LogTemp,Display,TEXT("ARRIVAL route %s checks=%d errors=%d PIE=%d"),Errors?TEXT("FAIL"):TEXT("PASS"),Checks,Errors,World->WorldType==EWorldType::PIE);
            bDone=true;
            if (World->WorldType!=EWorldType::PIE) FPlatformMisc::RequestExit(false);
        }
        return;
    }
    PC->SetControlRotation(D.Rotation());
    AddMovementInput(D.GetSafeNormal());
}
