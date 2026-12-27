#include "SFVTransitMode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "UnrealClient.h"
#include "Engine/GameViewportClient.h"
#include "DrawDebugHelpers.h"
#include "ShaderCompiler.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"

namespace Route
{
    struct FCue
    {
        const TCHAR* Name;
        FVector P, Aim;
        bool bReserve=false;
    };

    static const FCue Frames[]={
        {TEXT("01_Main"),{292,-46,160},{786,71,151}},
        {TEXT("02_Glass"),{428,-29,160},{699,206,166}},
        {TEXT("03_Risers"),{809,112,160},{578,-159,147}},
        {TEXT("04_Switch"),{647,368,160},{745,512,152}},
        {TEXT("05_Feed"),{1089,112,160},{1099,173,140}},
        {TEXT("06_Reserve"),{292,-46,160},{786,71,151},true},
        {TEXT("07_Portal"),{1050,-35,160},{1530,19,154}},
        {TEXT("08_Return"),{1294,36,160},{736,-48,149}},
        {TEXT("09_Duct"),{856,119,160},{1130,-101,243}},
        {TEXT("10_Low"),{292,-46,100},{786,71,125}},
        {TEXT("11_LowReserve"),{292,-46,100},{786,71,125},true},
        {TEXT("12_Lock"),{1477,41,160},{1781,-64,145}},
        {TEXT("13_Pane"),{518,109,160},{522,443,154}},
        {TEXT("14_LowRail"),{674,-13,100},{686,-148,117}},
        {TEXT("15_Inside"),{470,430,160},{768,148,155}},
        {TEXT("16_Battery"),{1138,11,160},{582,-25,148},true},
        {TEXT("17_Trays"),{966,-19,160},{702,139,236}},
        {TEXT("18_Hatch"),{230,-77,160},{233,-172,124}},
        {TEXT("19_Cill"),{909,60,100},{879,185,45}},
        {TEXT("20_ReturnLow"),{1294,36,100},{736,-48,126}},
        {TEXT("21_Corridor"),{98,6,160},{1009,-8,127}},
        {TEXT("22_Climate"),{293,79,160},{711,-51,163}},
        {TEXT("23_GlassReserve"),{428,-29,160},{699,206,166},true},
        {TEXT("24_Pressure"),{464,-20,160},{516,-154,145}},
    };
}

void ASFVTransitWalker::Look(FVector Position,FVector Target,bool bLow)
{
    auto* PC=CastChecked<APlayerController>(GetController());
    if (!Mode.IsEmpty() || bRun)
    {
        GetCapsuleComponent()->SetCapsuleSize(34,bLow?56:88);
        Eye->SetRelativeLocation(FVector(0,0,bLow?41.85:69.85));
    }
    const FVector P=Position-Eye->GetRelativeLocation();
    SetActorLocation(P,false);
    PC->SetControlRotation((Target-Position).Rotation());
}

void ASFVTransitWalker::Visit(int32 Index)
{
    const auto& F=Route::Frames[Index];
    if (!bRun && Mode.IsEmpty() && bIsCrouched) UnCrouch();
    Look(F.P,F.Aim,F.P.Z<120);
    SetSupply(F.bReserve);
}

void ASFVTransitWalker::Capture()
{
    auto* PC=CastChecked<APlayerController>(GetController());
    const FString Dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())/Mode;
    if (FScreenshotRequest::IsScreenshotRequested()) return;
    if (Mode==TEXT("grille"))
    {
        // Approach and withdraw from the 02 door, then hold one view at each forced LOD.
        const int32 Frame=Count++-145;
        const int32 I=FMath::Clamp(Frame,0,180);
        const FVector P(Frame>=181?570.:405.+3.5*FMath::Abs(90-I),60.,160.);
        Look(P,P+FVector(-500.,-193.,-68.));
        if (Frame==181 || Frame==241)
            PC->ConsoleCommand(Frame==181?TEXT("r.ForceLOD 0"):TEXT("r.ForceLOD 1"));
        if (Frame>=0 && Frame<=180)
            FScreenshotRequest::RequestScreenshot(Dir/FString::Printf(TEXT("%04d.png"),Frame),false,false);
        if (Frame==240 || Frame==300)
            FScreenshotRequest::RequestScreenshot(Dir/(Frame==240?TEXT("Near.png"):TEXT("Far.png")),false,false);
        if (Frame==301)
        {
            UE_LOG(LogTemp,Display,TEXT("TRANSIT capture PASS grille 181 + 2"));
            FPlatformMisc::RequestExit(false);
            bDone=true;
        }
        return;
    }
    if (Mode==TEXT("film"))
    {
        const int32 Frame=Count++-92;
        const double T=FMath::Clamp(Frame/540.,0.,1.);
        const FVector P(99.+1550.*T,24.*FMath::Sin(2*PI*T),160.);
        const double A=FMath::Exp(-FMath::Square((T-.276)*8.3));
        const double B=FMath::Exp(-FMath::Square((T-.587)*9.5));
        Look(P,P+FVector(303,191*A-185*B,-7+18*A));
        if (Frame==357) SetSupply(true);
        if (Frame>=0 && Frame<540)
            FScreenshotRequest::RequestScreenshot(Dir/FString::Printf(TEXT("%04d.png"),Frame),false,false);
        if (Frame==540)
        {
            UE_LOG(LogTemp,Display,TEXT("TRANSIT capture PASS film 540"));
            FPlatformMisc::RequestExit(false);
            bDone=true;
        }
        return;
    }
    static const TCHAR* Debug[]={TEXT("lit"),TEXT("unlit"),TEXT("lightingonly"),TEXT("lit_detaillighting"),
        TEXT("visualizebuffer"),TEXT("wireframe"),TEXT("shadercomplexity"),TEXT("lodcoloration"),
        TEXT("collisionpawn"),TEXT("lit"),TEXT("lit"),TEXT("lit")};
    const bool bInspect=Mode.EndsWith(TEXT("inspect"));
    const bool bCompare=Mode==TEXT("compare");
    const int32 Limit=bInspect?UE_ARRAY_COUNT(Debug):bCompare?6:UE_ARRAY_COUNT(Route::Frames);
    const int32 I=bInspect ? (Step==8?6:0) : bCompare ? Step%2 : Step;
    const auto& View=Route::Frames[I];
    if (Count++==0)
    {
        Visit(I);
        if (bInspect)
        {
            PC->ConsoleCommand(FString(TEXT("viewmode "))+Debug[Step]);
            if (Step==4) PC->ConsoleCommand(TEXT("r.BufferVisualizationTarget WorldNormal"));
            if (Step==9 || Step==10) PC->ConsoleCommand(TEXT("show collision"));
            if (Step==10) PC->ConsoleCommand(TEXT("show navigation"));
            if (Step==11) PC->ConsoleCommand(TEXT("show navigation"));
            if (Step==11) SetSupply(true);
        }
        if (bCompare)
            PC->ConsoleCommand(Step<2?TEXT("r.ForceLOD 0"):Step<4?TEXT("r.ForceLOD 1"):TEXT("r.ForceLOD -1"));
    }
    if (bInspect && Step==10 && Count==54)
    {
        // Render sampled walkable cells in-world, including rooms beyond the glass.
        auto* Nav=FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
        int32 Cells=0;
        for (int X=20;Nav && X<1800;X+=20)
            for (int Y=-180;Y<581;Y+=20)
            {
                FNavLocation Hit;
                const FVector Probe(X,Y,4);
                if (!Nav->ProjectPointToNavigation(Probe,Hit,FVector(3,3,20)) ||
                    FVector::Dist2D(Probe,Hit.Location)>4.) continue;
                DrawDebugSolidBox(GetWorld(),Hit.Location+FVector(0,0,1),FVector(8.7,8.7,.22),FColor(16,135,83),false,2.f);
                ++Cells;
            }
        auto* Path=UNavigationSystemV1::FindPathToLocationSynchronously(this,{300,0,4},{900,418,4});
        if (Path && !Path->IsPartial())
            for (int i=1;i<Path->PathPoints.Num();++i)
                DrawDebugLine(GetWorld(),Path->PathPoints[i-1]+FVector(0,0,5),Path->PathPoints[i]+FVector(0,0,5),
                    FColor(255,200,30),false,2.f,0,4.f);
        UE_LOG(LogTemp,Display,TEXT("TRANSIT navigation sampled cells %d"),Cells);
    }
    if (bInspect && Step==11 && Count==1) FlushPersistentDebugLines(GetWorld());
    if (Count<(Step?90:350)) return;
#if WITH_EDITOR
    if (GShaderCompilingManager && GShaderCompilingManager->IsCompiling()) { Count=2; return; }
#endif
    const FString Name=bInspect ? FString::Printf(TEXT("%02d_%s"),Step,Debug[Step]) :
        bCompare ? FString::Printf(TEXT("%02d_LOD_%s"),Step,View.Name) : View.Name;
    int32 W,H;
    PC->GetViewportSize(W,H);
    FCollisionQueryParams Params(SCENE_QUERY_STAT(TransitCamera),false,this);
    const bool bHit=GetWorld()->OverlapBlockingTestByChannel(GetActorLocation(),FQuat::Identity,ECC_Pawn,
                 FCollisionShape::MakeCapsule(34,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),Params);
    if (bHit) ++Errors;
    UE_LOG(LogTemp,Display,TEXT("TRANSIT shot %s Eye=%s Look=%s Power=%d W=%d H=%d Overlap=%d"),*Name,
         *Eye->GetComponentLocation().ToString(),*View.Aim.ToString(),bReserve,W,H,bHit);
    FScreenshotRequest::RequestScreenshot(Dir/(Name+TEXT(".png")),false,false);
    Count=0;
    if (++Step>=Limit)
    {
        UE_LOG(LogTemp,Display,TEXT("TRANSIT capture %s %d camera errors"),Errors?TEXT("FAIL"):TEXT("PASS"),Errors);
        FPlatformMisc::RequestExit(false);
        bDone=true;
    }
}
