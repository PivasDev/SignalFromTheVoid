#include "SFVArrivalMode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "GameFramework/PlayerController.h"
#include "ShaderCompiler.h"
#include "UnrealClient.h"

namespace Arrival
{
    struct FShot { const TCHAR* Name; FVector At,Target; int Power=0; float Open=1,Gate=0; bool Torch=false; };
    static const FShot Views[]={
        {TEXT("01_Closed"),{0,0,160},{800,0,160},0,0},
        {TEXT("02_First"),{0,0,160},{800,0,160}},
        {TEXT("03_Sill"),{200,0,160},{780,0,131}},
        {TEXT("04_Reverse"),{737,-29,160},{196,6,136}},
        {TEXT("05_Panel"),{91,96,160},{161,108,133},0,0},
        {TEXT("06_Cage"),{118,19,160},{-96,-117,134}},
        {TEXT("07_Approach"),{431,26,160},{770,-66,147}},
        {TEXT("08_Post"),{612,13,160},{803,-157,152},0,1,1},
        {TEXT("09_Intercom"),{685,-105,160},{773,-115,142}},
        {TEXT("10_Diagonal"),{-82,-143,160},{147,38,135},0,0},
        {TEXT("11_ThresholdLow"),{102,-7,100},{197,0,15}},
        {TEXT("12_Handle"),{674,102,160},{762,106,122}},
        {TEXT("13_Freight"),{601,34,160},{421,177,104}},
        {TEXT("14_Lift"),{384,26,160},{199,0,143}},
        {TEXT("15_Sliding"),{0,0,160},{800,0,160},0,.48f},
        {TEXT("16_Axis165"),{0,0,165},{3590,0,165},0,1,1},
        {TEXT("17_Office"),{833,0,160},{1085,-296,152},0,1,1},
        {TEXT("18_ReturnLow"),{735,-28,100},{200,0,132}},
        {TEXT("19_OpenGate"),{200,0,160},{780,0,131},0,1,1},
        {TEXT("20_ReserveCab"),{0,0,160},{800,0,160},1},
        {TEXT("21_ReserveSill"),{200,0,160},{780,0,131},1},
        {TEXT("22_ReserveBack"),{737,-29,160},{196,6,136},1},
        {TEXT("23_OutCab"),{0,0,160},{800,0,160},2},
        {TEXT("24_OutSill"),{200,0,160},{780,0,131},2},
        {TEXT("25_OutBack"),{737,-29,160},{196,6,136},2},
        {TEXT("26_TorchCab"),{0,0,160},{800,0,160},2,1,0,true},
        {TEXT("27_TorchSill"),{200,0,160},{780,0,131},2,1,0,true},
        {TEXT("28_TorchBack"),{737,-29,160},{196,6,136},2,1,0,true},
        {TEXT("29_Railing"),{-43,176,160},{-93,278,108}},
        {TEXT("30_Air"),{78,-112,160},{-169,19,249}},
        {TEXT("31_Deck"),{34,128,100},{45,125,0}},
        {TEXT("32_Repair"),{-86,-75,100},{-185,-76,83}}
    };
}
void ASFVArrivalWalker::Look(FVector P,FVector Target,bool Low)
{
    if (!Mode.IsEmpty())
    {
        GetCapsuleComponent()->SetCapsuleSize(34,Low?56:88);
        Eye->SetRelativeLocation({0,0,Low?41.85:69.85});
    }
    SetActorLocation(P-Eye->GetRelativeLocation(),false);
    GetController()->SetControlRotation((Target-P).Rotation());
}
void ASFVArrivalWalker::Visit(int32 Index)
{
    const auto& V=Arrival::Views[Index];
    if (Mode.IsEmpty()) UnCrouch();
    Look(V.At,V.Target,V.At.Z<120);
    SetSupply(V.Power);
    Torch->SetVisibility(V.Torch);
    Machine->bStopped=false;
    Machine->bWantOpen=V.Open>0;
    Machine->bUnlocked=V.Gate>0;
    Machine->Pose(V.Open,V.Gate);
}
void ASFVArrivalWalker::Capture()
{
    if (FScreenshotRequest::IsScreenshotRequested()) return;
    const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())/Mode;
#if WITH_EDITOR
    if (GShaderCompilingManager && GShaderCompilingManager->IsCompiling()) return;
#endif
    auto Shot=[&](FString Name)
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(ArrivalCamera),false,this);
        const bool Hit=GetWorld()->OverlapBlockingTestByChannel(GetActorLocation(),FQuat::Identity,ECC_Pawn,
            FCollisionShape::MakeCapsule(34,GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),Q);
        if (Hit) ++Errors;
        UE_LOG(LogTemp,Display,TEXT("ARRIVAL shot %s Eye=%s Rot=%s supply=%d torch=%d door=%.3f gate=%.3f overlap=%d"),
            *Name,*Eye->GetComponentLocation().ToString(),*Eye->GetComponentRotation().ToString(),Power,Torch->IsVisible(),
            Machine->Opening,Machine->Release,Hit);
        FScreenshotRequest::RequestScreenshot(Folder/(Name+TEXT(".png")),false,false);
    };
    if (Mode==TEXT("stability") || Mode==TEXT("ecostability"))
    {
        // Repeat one walk, independent of wall time. Hold each cut for streaming and TAA.
        static constexpr int Durations[] = {54,60,156};
        if (Step<UE_ARRAY_COUNT(Durations))
        {
            const int Frame=Count++-(Step?75:180);
            const int I=FMath::Max(Frame,0);
            if (Frame<0) Machine->Pose(1,1);
            if (Step==0)
                Look({110.+I*3.2,0,160},{196,60,151});
            else if (Step==1)
                Look({941.+I*6.7,-85,160},{1381,-87,200});
            else
            {
                // 6.5 m to 0.64 m, back out beyond two metres, then up to the stop.
                const double D=I<=85 ? 650.-6.9*I : I<=118 ? 63.5+6.*(I-85) : 261.5-6.2*(I-118);
                Look({3573.-D,0,160},{3573,0,132});
            }
            if (Frame>=0) Shot(FString::Printf(TEXT("%d_%03d"),Step,Frame));
            if (Count==(Step?75:180)+Durations[Step]) { ++Step; Count=0; }
            return;
        }
    }
    else if (Mode==TEXT("detail"))
    {
        static const Arrival::FShot Details[]={
            {TEXT("JambIn"),{155,8,160},{183,64,167}},
            {TEXT("JambOut"),{232,-5,160},{211,60,147}},
            {TEXT("Beacon"),{1215,-86,160},{1381,-87,200}},
            {TEXT("BeaconNear"),{1314,-77,160},{1381,-87,200}},
            {TEXT("Vent"),{1044,-108,160},{1380,-145,55}},
            {TEXT("Grille"),{3090,0,160},{3588,0,79}},
            {TEXT("WheelFar"),{3020,0,160},{3573,0,132}},
            {TEXT("Wheel"),{3318,0,160},{3573,0,132}},
            {TEXT("WheelNear"),{3453,0,160},{3573,0,132}},
            {TEXT("WheelStop"),{3541,0,160},{3573,0,132}},
            {TEXT("WheelReserve"),{3318,0,160},{3573,0,132},1},
            {TEXT("WheelTorch"),{3318,0,160},{3573,0,132},2,1,1,true}
        };
        if (Step<UE_ARRAY_COUNT(Details))
        {
            const auto& V=Details[Step];
            if (Count++==0)
            {
                Machine->Pose(1,1);
                SetSupply(V.Power);
                Torch->SetVisibility(V.Torch);
                Look(V.At,V.Target);
            }
            if (Count<(Step?80:240)) return;
            Shot(V.Name);
            ++Step; Count=0; return;
        }
    }
    else if (Mode==TEXT("film"))
    {
        const int I=Count++-130;
        float T=FMath::Clamp((I-83)/177.f,0.f,1.f);
        double X=742*FMath::SmoothStep(0.f,1.f,T);
        const float Glance=FMath::Exp(-FMath::Square((T-.75f)*6.f));
        Look({X,0,160},{X+260,-91.*Glance,160.-12.*T});
        Machine->Pose(FMath::Clamp((I-24)/44.f,0.f,1.f),FMath::Clamp((I-215)/39.f,0.f,1.f));
        if (I>=0 && I<270) Shot(FString::Printf(TEXT("%04d"),I));
        if (I<270) return;
    }
    else
    {
        const bool Inspect=Mode==TEXT("inspect");
        static const int Probe[]={1,2,3,2,3};
        const int Limit=Inspect?5:UE_ARRAY_COUNT(Arrival::Views);
        if (Step<Limit)
        {
            const int Index=Inspect?Probe[Step]:Step;
            if (Count++==0)
            {
                Visit(Index);
                if (Inspect && Step==0) CastChecked<APlayerController>(GetController())->ConsoleCommand(TEXT("show collision"));
                if (Inspect && Step==3) CastChecked<APlayerController>(GetController())->ConsoleCommand(TEXT("show collision"));
            }
            if (Count<(Step?73:282)) return;
            Shot(Inspect?FString::Printf(TEXT("diag_%d"),Step):FString(Arrival::Views[Index].Name));
            ++Step;
            Count=0;
            return;
        }
    }
    UE_LOG(LogTemp,Display,TEXT("ARRIVAL capture %s errors=%d"),Errors?TEXT("FAIL"):TEXT("PASS"),Errors);
    bDone=true;
    FPlatformMisc::RequestExit(false);
}
