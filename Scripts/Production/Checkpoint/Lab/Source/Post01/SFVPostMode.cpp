#include "SFVPostMode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Light.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#include "RenderTimer.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Post01, "Post01");

struct FPostView
{
    const TCHAR* Name;
    FVector Position, Aim;
    bool bReserve = false;
};

static const FPostView Views[] = {
    {TEXT("01_Wide"), {856, 91, 165}, {1150,-239,145}},
    {TEXT("02_Entry"), {782,0,165}, {1320,-105,145}},
    {TEXT("03_Post"), {934,33,165}, {991,-298,149}},
    {TEXT("04_Surface"), {1156,-218,165}, {1114,-279,105}},
    {TEXT("05_Intercom"), {995,-226,165}, {1000,-280,151}},
    {TEXT("06_Reserve"), {856,91,165}, {1150,-239,145},true},
    {TEXT("07_Landing"), {812,0,165}, {1150,-306,146}},
    {TEXT("08_Return"), {1320,-132,165}, {985,113,151}},
    {TEXT("09_Terminal"), {900,-200,165}, {900,-435,133}},
};

ASFVPostMode::ASFVPostMode()
{
    DefaultPawnClass = ASFVInspector::StaticClass();

}

ASFVInspector::ASFVInspector()
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(34,90);
    Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
    Eye->SetupAttachment(RootComponent);
    Eye->SetRelativeLocation(FVector(0,0,75));
    Eye->bUsePawnControlRotation = true;
    Eye->FieldOfView = 90;
    Eye->bConstrainAspectRatio = false;
    GetCharacterMovement()->MaxWalkSpeed = 180;
    GetCharacterMovement()->MaxStepHeight = 18;
}

void ASFVInspector::Reserve(bool Enabled)
{
    bReserve = Enabled;
    for (TActorIterator<ALight> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag("Day") || It->ActorHasTag("Night"))
            It->GetLightComponent()->SetVisibility(It->ActorHasTag(Enabled ? "Night" : "Day"));
    }
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag("Day") || It->ActorHasTag("Night"))
            It->SetActorHiddenInGame(!It->ActorHasTag(Enabled ? "Night" : "Day"));
    }
}

void ASFVInspector::SetView(int32 Index)
{
    const FPostView& View = Views[Index];
    SetActorLocation(View.Position-Eye->GetRelativeLocation(),false);
    GetController()->SetControlRotation((View.Aim-View.Position).Rotation());
    Reserve(View.bReserve);
}

void ASFVInspector::BeginPlay()
{
    Super::BeginPlay();
    bAuto = FParse::Param(FCommandLine::Get(), TEXT("PostShots"));
    bRun = FParse::Param(FCommandLine::Get(), TEXT("PostBench"));
    bRoute = FParse::Param(FCommandLine::Get(), TEXT("PostRoute"));
    bKeys = FParse::Param(FCommandLine::Get(), TEXT("PostKeys"));
    bFilm = FParse::Param(FCommandLine::Get(), TEXT("PostFilm"));
    bInspect = FParse::Param(FCommandLine::Get(), TEXT("PostInspect"));
    bTest = FParse::Param(FCommandLine::Get(), TEXT("PostWalkTest"));
    bLong = FParse::Param(FCommandLine::Get(), TEXT("PostLong"));
    if (bAuto || bRun || bInspect)
        GetCharacterMovement()->DisableMovement();
    else
    {
        // Walking movement keeps the capsule about 2.15 cm above the floor.
        Eye->SetRelativeLocation(FVector(0,0,72.85));
    }
    Samples = TEXT("frame,wall_ms,game_ms,render_ms,gpu_ms,draws,primitives,width,height\n");
    Reserve(false);
}

void ASFVInspector::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    APlayerController* PC = Cast<APlayerController>(GetController());
    if (!PC || !PC->IsLocalController()) return;
    if (bFilm)
    {
        ++Count;
        PC->SetControlRotation(FRotator(-4,0,0));
        if (Count>40 && GetActorLocation().X<1750) Drive(1,0);
        if (Count>=40 && Count<220)
        {
            const FString Name=FString::Printf(TEXT("Walk/%04d.png"),Count-40);
            FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())/Name,false,false);
        }
        if (Count==225)
        {
            UE_LOG(LogTemp,Display,TEXT("POST film finish %s"),*GetActorLocation().ToString());
            FPlatformMisc::RequestExit(false);
        }
        return;
    }
    if (bInspect) { Inspect(PC); return; }
    if (bRoute) { Route(PC); return; }
    if (bTest)
    {
        if (!Count++) Start=FPlatformTime::Seconds();
        const double Elapsed=FPlatformTime::Seconds()-Start;
        PC->SetControlRotation(FRotator::ZeroRotator);
        if (Elapsed>1 && Step==0)
        {
            UE_LOG(LogTemp,Display,TEXT("POST walking from %s"),*Eye->GetComponentLocation().ToString());
            Step=1;
        }
        if (Step==1) AddMovementInput(FVector::ForwardVector);
        if (Elapsed>3.1 && Step==1)
        {
            UE_LOG(LogTemp,Display,TEXT("POST walking at %s ground %d"),*Eye->GetComponentLocation().ToString(),
                GetCharacterMovement()->IsMovingOnGround()?1:0);
            Reserve(true);
            Step=2;
        }
        if (Elapsed>4 && Step==2)
        {
            const FVector P=Eye->GetComponentLocation();
            const bool bOK=P.X>1090 && P.X<1340 && FMath::Abs(P.Y)<3 && FMath::Abs(P.Z-165)<4
                && GetCharacterMovement()->IsMovingOnGround() && bReserve;
            UE_LOG(LogTemp,Display,TEXT("POST walking result %s %s"),bOK?TEXT("PASS"):TEXT("FAIL"),*P.ToString());
            FPlatformMisc::RequestExit(false);
        }
        return;
    }
    if (!bAuto && !bRun)
    {
        if (bKeys) TestControls(PC);
        float X,Y;
        PC->GetInputMouseDelta(X,Y);
        AddControllerYawInput(X * .13f);
        AddControllerPitchInput(Y * -.13f);
        Drive(float(PC->IsInputKeyDown(EKeys::W))-float(PC->IsInputKeyDown(EKeys::S)),
              float(PC->IsInputKeyDown(EKeys::D))-float(PC->IsInputKeyDown(EKeys::A)));
        if (PC->WasInputKeyJustPressed(EKeys::E)) Reserve(!bReserve);
        if (PC->WasInputKeyJustPressed(EKeys::Escape)) FPlatformMisc::RequestExit(false);
        const FKey Keys[] = {EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
        for (int i=0;i<UE_ARRAY_COUNT(Keys);++i)
            if (PC->WasInputKeyJustPressed(Keys[i])) SetView(i);
        return;
    }
    const FString Dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
    ++Count;
    if (bAuto)
    {
        if (Count==1) SetView(Step);
        if (Count==(Step==0?360:100))
        {
            UE_LOG(LogTemp,Display,TEXT("POST shot %s loc %s"),Views[Step].Name,*Eye->GetComponentLocation().ToString());
            FScreenshotRequest::RequestScreenshot(Dir/TEXT("Shots")/(FString(Views[Step].Name)+TEXT(".png")),false,false);
        }
        if (Count>(Step==0?370:110) && !FScreenshotRequest::IsScreenshotRequested())
        {
            Count=0;
            if (++Step==UE_ARRAY_COUNT(Views)) FPlatformMisc::RequestExit(false);
        }
        return;
    }
    // Repeat the same path after a full warm-up loop. Sample wall clock independently of tick clamping.
    if (bSaved)
    {
        if (++Step==25) FPlatformMisc::RequestExit(false);
        return;
    }
    const double Now=FPlatformTime::Seconds();
    if (Count==1) Start=Now;
    const double Pass=bLong?20.:6.;
    const double Time=Now-Start;
    const int Stops[]={1,9,0,2,8,4,3,2,7,5,9,1};
    const FPostView Centre={TEXT("Bend"),{870,0,165},{1220,-185,155}};
    const float T=FMath::Fmod(Time,Pass)*11./Pass;
    const int I=FMath::Min(10,FMath::FloorToInt(T));
    const FPostView& A=Stops[I]==9?Centre:Views[Stops[I]];
    const FPostView& B=Stops[I+1]==9?Centre:Views[Stops[I+1]];
    const float Blend=FMath::SmoothStep(0.f,1.f,T-I);
    const FVector EyePos=FMath::Lerp(A.Position,B.Position,Blend);
    SetActorLocation(EyePos-FVector(0,0,75),false);
    PC->SetControlRotation((FMath::Lerp(A.Aim,B.Aim,Blend)-EyePos).Rotation());
    if (bReserve!=(I>=8)) Reserve(I>=8);
    if (Time<Pass && Count%5==1)
    {
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PostRoute),false,this);
        ++Checks;
        if (GetWorld()->OverlapBlockingTestByChannel(EyePos-FVector(0,0,73),FQuat::Identity,
            ECC_Pawn,FCollisionShape::MakeCapsule(34,90),Query))
        {
            if (++Blocked<5) UE_LOG(LogTemp,Warning,TEXT("POST blocked at %s"),*EyePos.ToString());
        }
    }
    if (Time>=Pass)
    {
        int W,H;
        PC->GetViewportSize(W,H);
        Samples+=FString::Printf(TEXT("%d,%.5f,%.5f,%.5f,%.5f,%d,%d,%d,%d\n"),
            Count,1000*(Now-Last), FPlatformTime::ToMilliseconds(GGameThreadTime),
            FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),
            GNumDrawCallsRHI[0], GNumPrimitivesDrawnRHI[0],W,H);
    }
    Last=Now;
    if (Time>=Pass*(bLong?10.:2.))
    {
        bSaved=true;
        FTextureMemoryStats Mem;
        RHIGetTextureMemoryStats(Mem);
        UE_LOG(LogTemp,Display,TEXT("POST capsule checks %d blocked %d, streaming %.2f MiB non-streaming %.2f MiB pool %.2f MiB"),
          Checks,Blocked,Mem.StreamingMemorySize/1048576.,Mem.NonStreamingMemorySize/1048576.,Mem.TexturePoolSize/1048576.);
        FFileHelper::SaveStringToFile(Samples,*(Dir/TEXT("Post.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        PC->ConsoleCommand(TEXT("stat streaming"));
        PC->ConsoleCommand(TEXT("sg.ShadowQuality"));
        PC->ConsoleCommand(TEXT("sg.TextureQuality"));
        PC->ConsoleCommand(TEXT("r.SSR.Quality"));
        PC->ConsoleCommand(TEXT("r.ScreenPercentage"));
    }

}
