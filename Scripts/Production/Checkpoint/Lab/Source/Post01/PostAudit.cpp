#include "SFVPostMode.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "DrawDebugHelpers.h"
#include "UnrealClient.h"

void ASFVInspector::Drive(float Forward, float Right)
{
    AddMovementInput(GetActorForwardVector(),Forward);
    AddMovementInput(GetActorRightVector(),Right);
}

void ASFVInspector::Probe()
{
    const auto* Move=GetCharacterMovement();
    UE_LOG(LogTemp,Display,TEXT("POST spawn %s capsule %.1f %.1f step %.1f slope %.1f PIE=%d"),
        *GetActorLocation().ToString(),GetCapsuleComponent()->GetScaledCapsuleRadius(),
        GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Move->MaxStepHeight,Move->GetWalkableFloorAngle(),
        GetWorld()->WorldType==EWorldType::PIE);
    FCollisionQueryParams Q(SCENE_QUERY_STAT(PostProbe),false,this);
    auto Check=[&](FVector A,FVector B,int Height,bool ExpectHit)
    {
        FHitResult H;
        const bool Hit=Height ? GetWorld()->SweepSingleByChannel(H,A,B,FQuat::Identity,ECC_Pawn,
            FCollisionShape::MakeCapsule(34,Height),Q) : GetWorld()->LineTraceSingleByChannel(H,A,B,ECC_Visibility,Q);
        ++Checks;
        if (Hit!=ExpectHit) ++Blocked;
        if (Hit || ExpectHit)
        {
            const auto* C=Cast<UStaticMeshComponent>(H.GetComponent());
            UE_LOG(LogTemp,Display,TEXT("POST %s %s HH%d %s -> %s contact %s centre %s %s.%s %s profile %s"),
                Hit==ExpectHit?TEXT("OK"):TEXT("MISMATCH"),Height?TEXT("Pawn"):TEXT("Visibility"),Height,
                *A.ToString(),*B.ToString(),*H.ImpactPoint.ToString(),*H.Location.ToString(),*GetNameSafe(H.GetActor()),
                *GetNameSafe(C),C?*GetPathNameSafe(C->GetStaticMesh()):TEXT("-"),C?*C->GetCollisionProfileName().ToString():TEXT("-"));
        }
    };
    for (int HH : {88,90,0})
    {
        for (double Y : {-20.,0.,20.})
        {
            Check({790,Y,93},{660,Y,93},HH,false);
            Check({790,Y,93},{1780,Y,93},HH,false);
            Check({1780,Y,93},{660,Y,93},HH,false);
        }
        Check({660,0,93},{550,0,93},HH,true);
        Check({1780,0,93},{1910,0,93},HH,true);
        Check({1300,-160,93},{1300,-350,93},HH,true);
        Check({1100,140,93},{1100,330,93},HH,true);
        Check({1070,0,93},{1070,-330,93},HH,true);
        Check({900,0,93},{900,330,93},HH,true);
        Check({950,130,93},{1500,130,93},HH,true);
        Check({1630,0,93},{1630,180,93},HH,true);
        Check({690,0,93},{690,-330,93},HH,true);
        Check({800,0,93},{800,0,255},HH,true);
        Check({1400,0,93},{1400,0,255},HH,true);
        Check({1100,-200,93},{1100,205,93},HH,false);
        Check({920,-185,93},{1240,-185,93},HH,false);
        Check({1170,155,93},{970,155,93},HH,false);
    }
    for (int X=650;X<=1800;X+=10)
    {
        FHitResult Floor;
        ++Checks;
        if (!GetWorld()->LineTraceSingleByChannel(Floor,{double(X),0,50},{double(X),0,-10},ECC_Visibility,Q)
            || FMath::Abs(Floor.ImpactPoint.Z)>1.) ++Blocked;
    }
    UE_LOG(LogTemp,Display,TEXT("POST probes %d mismatch %d"),Checks,Blocked);
}

void ASFVInspector::Route(APlayerController* PC)
{
    // Each leg uses the same local axes as WASD. Do not move the capsule directly.
    struct FLeg { double X,Y,Yaw; };
    static const FLeg Path[]={{657,0,0},{1775,0,0},{657,0,0},{1775,0,90},{657,0,90},
        {1775,0,45},{1110,0,45},{1100,194,0},{962,147,0},{940,-175,0},{1260,-173,0},
        {1290,0,0},{1570,0,0},{1600,78,0},{1670,-78,0},{1560,0,0},{790,0,0}};
    const double Now=FPlatformTime::Seconds();
    if (!Count++) { Start=Now; Probe(); }
    if (Count<12) return;
    const FLeg L=Path[Step];
    FVector D=FVector(L.X,L.Y,0)-GetActorLocation();
    D.Z=0;
    if (D.Size()<8 || Now-Start>10.)
    {
        const bool OK=D.Size()<8 && GetCharacterMovement()->IsMovingOnGround();
        if (!OK) ++Blocked;
        UE_LOG(LogTemp,Display,TEXT("POST leg %d %s %s yaw %.1f reserve %d"),Step,OK?TEXT("PASS"):TEXT("FAIL"),
            *GetActorLocation().ToString(),L.Yaw,bReserve);
        Start=Now;
        if (++Step==3) Reserve(true);
        if (Step==6) Reserve(false);
        if (!OK || Step==UE_ARRAY_COUNT(Path))
        {
            UE_LOG(LogTemp,Display,TEXT("POST route %s"),Blocked?TEXT("FAIL"):TEXT("PASS"));
            bRoute=false;
            if (GetWorld()->WorldType!=EWorldType::PIE) FPlatformMisc::RequestExit(false);
        }
        return;
    }
    PC->SetControlRotation(FRotator(0,L.Yaw,0));
    D.Normalize();
    Drive(D.Dot(GetActorForwardVector()),D.Dot(GetActorRightVector()));
}

void ASFVInspector::Inspect(APlayerController* PC)
{
    static const TCHAR* Modes[]={TEXT("lit"),TEXT("unlit"),TEXT("lightingonly"),TEXT("lit_detaillighting"),
        TEXT("visualizebuffer"),TEXT("wireframe"),TEXT("shadercomplexity"),TEXT("lodcoloration"),
        TEXT("collisionpawn"),TEXT("lit"),TEXT("lit"),TEXT("lit"),TEXT("lit")};
    const FString Dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())/TEXT("Inspect");
    if (FScreenshotRequest::IsScreenshotRequested()) return;
    if (++Count==1)
    {
        if (Step==0) Probe();
        PC->ConsoleCommand(FString(TEXT("viewmode "))+Modes[Step]);
        if (Step==4) PC->ConsoleCommand(TEXT("r.BufferVisualizationTarget WorldNormal"));
        if (Step==9 || Step==10) PC->ConsoleCommand(TEXT("show collision"));
        Reserve(Step==11);
    }
    const int Warm=Step==0?120:48;
    const int Frame=Count-Warm;
    const double T=FMath::Max(Frame,0);
    const double X=Step==10?709:Step==12?1070:1290;
    SetActorLocation(FVector(X+.14*T,-8+.075*T,90),false);
    PC->SetControlRotation(FRotator(-5,18+.06*T,0));
    if (Step==9)
    {
        DrawDebugLine(GetWorld(),{1300,0,92},{1750,0,92},FColor::Cyan,false,0,0,2);
        DrawDebugCapsule(GetWorld(),{1460,0,92},88,34,FQuat::Identity,FColor::Yellow,false,0);
    }
    if (Frame>=0)
    {
        const FString Name=FString::Printf(TEXT("%02d_%s_%03d.png"),Step,Modes[Step],Frame);
        FScreenshotRequest::RequestScreenshot(Dir/Name,false,false);
        if (Frame+1>=(Step==0 || Step==1 || Step==4 || Step>=10?12:1))
        {
            Count=0;
            if (++Step==UE_ARRAY_COUNT(Modes)) { bInspect=false; bSaved=true; bRun=true; Step=0; }
        }
    }
}
