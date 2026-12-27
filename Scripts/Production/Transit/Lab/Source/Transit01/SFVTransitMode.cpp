#include "SFVTransitMode.h"
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Light.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Transit01, "Transit01");

ASFVTransitMode::ASFVTransitMode()
{
    DefaultPawnClass=ASFVTransitWalker::StaticClass();
}

ASFVTransitWalker::ASFVTransitWalker()
{
    PrimaryActorTick.bCanEverTick=true;
    GetCapsuleComponent()->InitCapsuleSize(34,88);
    Eye=CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
    Eye->SetupAttachment(GetCapsuleComponent());
    Eye->SetRelativeLocation({0,0,69.85});
    Eye->bUsePawnControlRotation=true;
    Eye->FieldOfView=90;
    Eye->bConstrainAspectRatio=false;
    UCharacterMovementComponent* Move=GetCharacterMovement();
    Move->NavAgentProps.bCanCrouch=true;
    Move->SetCrouchedHalfHeight(56.f);
    Move->MaxWalkSpeed=198;
    Move->MaxWalkSpeedCrouched=125;
    Move->MaxStepHeight=18;
}

void ASFVTransitWalker::DrawSigns(UCanvas* Canvas,int32 Width,int32 Height)
{
    UE_LOG(LogTemp,Display,TEXT("TRANSIT letters %d x %d"),Width,Height);
    if (!Canvas || Width!=2048 || Height!=2048) return;
    auto Line=[Canvas](const FText& Label,int X,int Y,int Size)
    {
        FCanvasTextItem Item(FVector2D(X,Y),Label,FSlateFontInfo(GEngine->GetLargeFont(),float(Size),TEXT("Bold")),FLinearColor::White);
        Item.bCentreX=true;
        Item.bCentreY=true;
        Canvas->DrawItem(Item);
    };
    Line(NSLOCTEXT("Transit01","Power","ЩИТОВАЯ"),570,95,65);
    Line(NSLOCTEXT("Transit01","Energy","СИЛОВОЙ ВВОД"),570,178,36);
    Line(NSLOCTEXT("Transit01","Sectors","СЕКТОР  Б"),1406,122,81);
    Line(NSLOCTEXT("Transit01","Check","ПРОХОДНАЯ"),1376,376,62);
}

void ASFVTransitWalker::BeginPlay()
{
    Super::BeginPlay();
    bRoute=FParse::Param(FCommandLine::Get(),TEXT("TransitRoute"));
    bRun=FParse::Param(FCommandLine::Get(),TEXT("TransitBench"));
    bLong=FParse::Param(FCommandLine::Get(),TEXT("TransitLong"));
    FParse::Value(FCommandLine::Get(),TEXT("TransitCapture="),Mode);
    if (bRun || !Mode.IsEmpty()) GetCharacterMovement()->DisableMovement();
    const auto Load=[](const TCHAR* Name)
    {
        const FString Path=FString(TEXT("/Game/SFV/Production/Chapter01/Transit/Materials/MI_"))+Name;
        return LoadObject<UMaterialInterface>(nullptr,*Path);
    };
    if (FParse::Param(FCommandLine::Get(),TEXT("TransitEco")))
    {
        UMaterialInterface* Lite=Load(TEXT("PaneLite"));
        check(Lite);
        int32 Glass=0;
        for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
        {
            auto* C=It->GetStaticMeshComponent();
            int32 Slot=C->GetMaterialIndex("MI_Pane");
            if (Slot>=0) { C->SetMaterial(Slot,Lite); ++Glass; }
        }
        UE_LOG(LogTemp,Display,TEXT("TRANSIT lite glass %d"),Glass);
    }
    White=Load(TEXT("Tube"));
    Off=Load(TEXT("Quiet"));
    Red=Load(TEXT("Safety"));
    Dim=Load(TEXT("ColdRed"));
    check(White && Off && Red && Dim);
    Letters=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(this,UCanvasRenderTarget2D::StaticClass(),2048,2048);
    if (Letters)
    {
        Letters->ClearColor=FLinearColor::Black;
        Letters->RenderTargetFormat=RTF_RGBA8;
        Letters->bAutoGenerateMips=true;
        Letters->OnCanvasRenderTargetUpdate.AddDynamic(this,&ASFVTransitWalker::DrawSigns);
        Letters->UpdateResource();
        Print=UMaterialInstanceDynamic::Create(Load(TEXT("Index")),this);
        Print->SetTextureParameterValue(TEXT("Letters"),Letters);
        Print->SetScalarParameterValue(TEXT("LettersActive"),1.f);
        for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
        {
            if (!It->ActorHasTag("Sign")) continue;
            USceneComponent* Root=It->GetRootComponent();
            UStaticMeshComponent* C=CastChecked<UStaticMeshComponent>(Root);
            const int32 Slot=C->GetMaterialIndex("MI_Index");
            UE_LOG(LogTemp,Display,TEXT("TRANSIT legend %s slot %d"),*It->GetName(),Slot);
            if (Slot>=0) C->SetMaterial(Slot,Print);
        }
    }
    Samples=TEXT("frame,time,wall,gt,rt,gpu,draws,tris,w,h,tex,nonstream,pool,vram,budget,rss,peakrss,required,overbudget,reserve\n");
    SetSupply(false);
    Hinge(90);
}

void ASFVTransitWalker::SetSupply(bool bNight)
{
    bReserve=bNight;
    for (TActorIterator<ALight> It(GetWorld());It;++It)
        if (It->ActorHasTag("Day") || It->ActorHasTag("Night"))
            It->GetLightComponent()->SetVisibility(It->ActorHasTag(bNight ? "Night":"Day"));
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        auto* C=It->GetStaticMeshComponent();
        if (It->ActorHasTag("MainLamp")) C->SetMaterial(C->GetMaterialIndex("MI_Tube"),bNight?Off:White);
        if (It->ActorHasTag("ReserveLamp")) C->SetMaterial(C->GetMaterialIndex("MI_ColdRed"),bNight?Red:Dim);
    }
}

void ASFVTransitWalker::Hinge(float Degrees)
{
    Opening=Degrees;
    const FRotator R(0,Degrees-90,0);
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        if (It->ActorHasTag("Door")) It->SetActorRotation(R);
        if (It->ActorHasTag("Handle"))
            It->SetActorLocationAndRotation(FVector(837.3,212,0)+R.RotateVector(FVector(0,110,99)),R);
    }
}

void ASFVTransitWalker::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* PC=Cast<APlayerController>(GetController());
    if (!PC || !PC->IsLocalController() || bDone) return;
    if (Letters && LetterTick<10 && ++LetterTick==10) Letters->FastUpdateResource();
    if (bRun) { Benchmark(); return; }
    if (!Mode.IsEmpty()) { Capture(); return; }
    Eye->SetRelativeLocation(FVector(0,0,bIsCrouched?41.85:69.85));
    if (bRoute) { WalkTest(); return; }
    float X,Y;
    PC->GetInputMouseDelta(X,Y);
    AddControllerYawInput(.13f*X);
    AddControllerPitchInput(-.13f*Y);
    AddMovementInput(GetActorForwardVector(),float(PC->IsInputKeyDown(EKeys::W))-float(PC->IsInputKeyDown(EKeys::S)));
    AddMovementInput(GetActorRightVector(),float(PC->IsInputKeyDown(EKeys::D))-float(PC->IsInputKeyDown(EKeys::A)));
    if (PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::C)) Crouch(); else UnCrouch();
    if (PC->WasInputKeyJustPressed(EKeys::E)) SetSupply(!bReserve);
    const FVector Location=GetActorLocation();
    const bool bCanSwing=FVector::Dist2D(Location,FVector(837.3,212,0))>165 || Location.Y<168;
    if (PC->WasInputKeyJustPressed(EKeys::F) && bCanSwing) bOpen=!bOpen;
    if (bCanSwing && Opening!=(bOpen?90.f:0.f))
        Hinge(FMath::FInterpConstantTo(Opening,bOpen?90.f:0.f,DeltaSeconds,90.f));
    if (PC->WasInputKeyJustPressed(EKeys::Escape) && GetWorld()->WorldType!=EWorldType::PIE)
        FPlatformMisc::RequestExit(false);
    const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    for (int32 I=0;I<UE_ARRAY_COUNT(Keys);++I)
        if (PC->WasInputKeyJustPressed(Keys[I])) Visit(I);
}
