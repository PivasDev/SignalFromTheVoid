#include "SFVArrivalMode.h"
#include "SFVUsePoint.h"
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Light.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Arrival01, "Arrival01");
#define LOCTEXT_NAMESPACE "Arrival01"

ASFVArrivalMode::ASFVArrivalMode()
{
    DefaultPawnClass=ASFVArrivalWalker::StaticClass();
    HUDClass=ASFVArrivalHUD::StaticClass();
}

void ASFVArrivalHUD::DrawHUD()
{
    Super::DrawHUD();
    auto* W=Cast<ASFVArrivalWalker>(GetOwningPawn());
    if (!W || W->bRun || W->bRoute || !W->Mode.IsEmpty() || !W->Machine) return;
    auto* P=GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(PlayerOwner);
    FText Hint;
    if (P && P->GetOwner()==W->Machine)
        Hint=W->Machine->IsActionAvailable(P)?FText::Format(LOCTEXT("Use","E    {0}"),W->Machine->ActionHint(P)):W->Machine->ActionHint(P);
    else if (GetWorld()->GetTimeSeconds()<7 && W->Machine->Opening==0)
        Hint=LOCTEXT("Start","Пробел    Открыть створки         E    Пульт справа         L    Освещение");
    else return;
    FCanvasTextItem Item(FVector2D(Canvas->SizeX*.5,Canvas->SizeY*.85),Hint,
        FSlateFontInfo(GEngine->GetLargeFont(),FMath::Max(13,Canvas->SizeY/58),TEXT("Bold")),FLinearColor(.94f,.88f,.69f));
    Item.bCentreX=true;
    Item.EnableShadow(FLinearColor::Black);
    Canvas->DrawItem(Item);
}

ASFVArrivalWalker::ASFVArrivalWalker()
{
    PrimaryActorTick.bCanEverTick=true;
    GetCapsuleComponent()->InitCapsuleSize(34,88);
    Eye=CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
    Eye->SetupAttachment(GetCapsuleComponent());
    Eye->SetRelativeLocation({0,0,69.85});
    Eye->bUsePawnControlRotation=true;
    Eye->FieldOfView=90;
    Eye->bConstrainAspectRatio=false;
    Torch=CreateDefaultSubobject<USpotLightComponent>(TEXT("Torch"));
    Torch->SetupAttachment(Eye);
    Torch->SetRelativeLocation({5,9,-8});
    Torch->SetIntensityUnits(ELightUnits::Candelas);
    Torch->SetIntensity(235);
    Torch->SetLightColor({.72f,.81f,.92f});
    Torch->SetAttenuationRadius(1690);
    Torch->SetInnerConeAngle(9);
    Torch->SetOuterConeAngle(31);
    Torch->SetCastShadows(true);
    Torch->SetVisibility(false);
    auto* Move=GetCharacterMovement();
    Move->NavAgentProps.bCanCrouch=true;
    Move->SetCrouchedHalfHeight(56.f);
    Move->MaxWalkSpeed=210;
    Move->MaxWalkSpeedCrouched=126;
    Move->MaxStepHeight=18;
}

void ASFVArrivalWalker::DrawSigns(UCanvas* Canvas,int32 Width,int32 Height)
{
    if (!Canvas || Width!=2048 || Height!=2048) return;
    const auto Line=[Canvas](int X,int Y,int Size,const FText& Label)
    {
        FCanvasTextItem Item(FVector2D(X,Y),Label,FSlateFontInfo(GEngine->GetLargeFont(),float(Size),TEXT("Bold")),FLinearColor::White);
        Item.bCentreX=true;
        Item.bCentreY=true;
        Canvas->DrawItem(Item);
    };
    Line(141,109,103,LOCTEXT("Number","01"));
    Line(698,109,93,LOCTEXT("Post","ПРОХОДНАЯ"));
    Line(1616,83,67,LOCTEXT("Livery","СЛУЖЕБНЫЙ"));
    Line(1616,164,38,LOCTEXT("Unit","ПОДЪЁМНИК   /   02"));
    Line(592,317,79,LOCTEXT("Home","ЖИЛОЙ СЕКТОР   ↑"));
    Line(1616,318,62,LOCTEXT("Dispatch","ДИСПЕТЧЕР"));
    Line(448,493,56,LOCTEXT("Safety","ВНИМАНИЕ"));
    Line(448,626,44,LOCTEXT("Rule1","НЕ ПРИСЛОНЯТЬСЯ"));
    Line(448,748,44,LOCTEXT("Rule2","К СТВОРКАМ ДВЕРИ"));
    Line(448,873,41,LOCTEXT("Rule3","ПРИ АВАРИИ НАЖАТЬ"));
    Line(448,989,44,LOCTEXT("Rule4","КНОПКУ «СТОП»"));
    Line(1248,485,54,LOCTEXT("Unit2","ПС–02    № 4187"));
    Line(1248,595,43,LOCTEXT("Weight","ГРУЗ   ДО   2000 КГ"));
    Line(1248,676,34,LOCTEXT("Limit","НЕ БОЛЕЕ  12  ЧЕЛОВЕК"));
    Line(1248,757,33,LOCTEXT("Serviced","ОСМОТР     14 / 09"));
    Line(1824,479,63,LOCTEXT("Stop","СТОП"));
    Line(1824,606,51,LOCTEXT("Open","ДВЕРИ"));
    Line(1824,736,42,LOCTEXT("Radio","СВЯЗЬ  01"));
    Line(1248,925,99,LOCTEXT("Floor","− 01"));
    Line(1824,866,46,LOCTEXT("Press","ВЫЗОВ"));
    Line(1824,993,49,LOCTEXT("Bolt","ЗАСОВ"));
    Line(576,1149,73,LOCTEXT("Duty","СМЕНА   /   03"));
    Line(1600,1153,51,LOCTEXT("Edge","ОСТОРОЖНО   ПОРОГ"));
    Line(1444,1502,80,LOCTEXT("Area","РАЗГРУЗКА"));
    Line(720,1712,54,LOCTEXT("Serial","РМ   17 / 4"));
    Line(1776,1714,49,LOCTEXT("Line","ПС  /  02"));
    Line(1236,1922,86,LOCTEXT("Service","02    СЛУЖЕБНЫЙ ЛИФТ"));
}
void ASFVArrivalWalker::BeginPlay()
{
    Super::BeginPlay();
    Machine=GetWorld()->SpawnActor<ASFVArrivalControls>();
    bRoute=FParse::Param(FCommandLine::Get(),TEXT("ArrivalRoute"));
    bRun=FParse::Param(FCommandLine::Get(),TEXT("ArrivalBench"));
    FParse::Value(FCommandLine::Get(),TEXT("ArrivalCapture="),Mode);
    if (bRun || !Mode.IsEmpty()) GetCharacterMovement()->DisableMovement();
    auto Load=[](FString Asset)
    {
        return LoadObject<UMaterialInterface>(nullptr,*(FString(TEXT("/Game/SFV/Production/Chapter01/"))+Asset));
    };
    Letters=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(this,UCanvasRenderTarget2D::StaticClass(),2048,2048);
    Letters->ClearColor=FLinearColor::Black;
    Letters->RenderTargetFormat=RTF_RGBA8;
    Letters->bAutoGenerateMips=true;
    Letters->OnCanvasRenderTargetUpdate.AddDynamic(this,&ASFVArrivalWalker::DrawSigns);
    Letters->UpdateResource();
    Print=UMaterialInstanceDynamic::Create(Load(TEXT("Arrival/Materials/MI_Index")),this);
    Print->SetTextureParameterValue(TEXT("Letters"),Letters);
    Print->SetScalarParameterValue(TEXT("LettersActive"),1);
    for (const TCHAR* K : {TEXT("Quiet"),TEXT("Black"),TEXT("ColdRed"),TEXT("Safety")})
        Lit.Add(FName(K),Load(FString(TEXT("Transit/Materials/MI_"))+K));
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        auto* C=It->GetStaticMeshComponent();
        const int Slot=C->GetMaterialIndex(TEXT("MI_Index"));
        if (Slot>=0 && It->ActorHasTag("Arrival")) C->SetMaterial(Slot,Print);
        for (auto Name : C->GetMaterialSlotNames())
        {
            if (!Lit.Contains(Name)) Lit.Add(Name,C->GetMaterial(C->GetMaterialIndex(Name)));
        }
    }
    Samples=TEXT("frame,time,wall,gt,rt,gpu,draws,tris,w,h,tex,nonstream,pool,vram,budget,rss,peakrss,required,overbudget,reserve\n");
    SetSupply(0);
    if (bRun) Machine->Pose(1,1);
}

void ASFVArrivalWalker::SetSupply(int32 ModeId)
{
    if (ModeId==Power) return;
    Power=ModeId;
    bReserve=Power==1;
    for (TActorIterator<ALight> It(GetWorld());It;++It)
        It->GetLightComponent()->SetVisibility(Power!=2 && (It->ActorHasTag(Power?"Night":"Day") || It->ActorHasTag("Line")));
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        if (It->ActorHasTag("Day") || It->ActorHasTag("Night"))
        {
            It->SetActorHiddenInGame(Power==2 || !It->ActorHasTag(Power?"Night":"Day"));
            continue;
        }
        auto* C=It->GetStaticMeshComponent();
        auto Set=[this,C](FName Slot,FName K)
        {
            const int32 I=C->GetMaterialIndex(Slot);
            if (I>=0) C->SetMaterial(I,Lit.FindChecked(K));
        };
        Set("MI_Tube",Power?"Quiet":"MI_Tube");
        Set("MI_Bulb",Power?"Quiet":"MI_Bulb");
        Set("MI_ColdRed",bReserve?"Safety":"ColdRed");
        Set("MI_Scope",Power==2?"Black":"MI_Scope");
        Set("MI_Pilot",Power==2?"Black":"MI_Pilot");
        Set("MI_Signal",Power==2?"Black":"MI_Signal");
    }
}

void ASFVArrivalWalker::Tick(float Dt)
{
    Super::Tick(Dt);
    auto* PC=Cast<APlayerController>(GetController());
    if (!PC || !PC->IsLocalController() || bDone) return;
    if (Letters && LetterTick<10 && ++LetterTick==10) Letters->FastUpdateResource();
    if (bRun) { Benchmark(); return; }
    if (!Mode.IsEmpty()) { Capture(); return; }
    Eye->SetRelativeLocation(FVector(0,0,bIsCrouched?41.85:69.85));
    Machine->Advance(Dt);
    if (bRoute) { WalkTest(); return; }
    float X,Y;
    PC->GetInputMouseDelta(X,Y);
    AddControllerYawInput(.13f*X);
    AddControllerPitchInput(-.13f*Y);
    AddMovementInput(GetActorForwardVector(),float(PC->IsInputKeyDown(EKeys::W))-float(PC->IsInputKeyDown(EKeys::S)));
    AddMovementInput(GetActorRightVector(),float(PC->IsInputKeyDown(EKeys::D))-float(PC->IsInputKeyDown(EKeys::A)));
    if (PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::C)) Crouch(); else UnCrouch();
    if (PC->WasInputKeyJustPressed(EKeys::L)) SetSupply((Power+1)%3);
    if (PC->WasInputKeyJustPressed(EKeys::F)) Torch->ToggleVisibility();
    if (PC->WasInputKeyJustPressed(EKeys::SpaceBar) && GetActorLocation().X<260) Machine->PerformAction(Machine->Open,PC);
    if (PC->WasInputKeyJustPressed(EKeys::E))
    {
        if (auto* P=GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(PC))
            if (auto* A=Cast<ISFVAction>(P->GetOwner()); A && A->IsActionAvailable(P)) A->PerformAction(P,PC);
    }
    if (PC->WasInputKeyJustPressed(EKeys::Escape) && GetWorld()->WorldType!=EWorldType::PIE) FPlatformMisc::RequestExit(false);
    const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    for (int32 I=0;I<UE_ARRAY_COUNT(Keys);++I) if (PC->WasInputKeyJustPressed(Keys[I])) Visit(I);
}
#undef LOCTEXT_NAMESPACE
