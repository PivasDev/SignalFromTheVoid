#include "SFVWatchman.h"
#include "SFVEnemyComponent.h"
#include "Audio/SFVAudioSubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Interaction/SFVUsePoint.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "Signal/SFVReceiverComponent.h"
#include "Sound/SoundBase.h"

#define LOCTEXT_NAMESPACE "R17"
ASFVWatchman::ASFVWatchman()
{
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
    Brain=CreateDefaultSubobject<USFVEnemyComponent>(TEXT("Senses"));
    Brain->SightRange=1050;
    Brain->HalfAngle=65;
    Brain->MemorySeconds=4.5f;
    Circuit=CreateDefaultSubobject<USFVCheckpointPart>(TEXT("Feed"));
    Circuit->PersistentId=TEXT("R17.Power");
}
ASFVWatchman* ASFVWatchman::Find(UWorld* World)
{
    if (World)
        for (TActorIterator<ASFVWatchman> It(World); It; ++It) return *It;
    return nullptr;
}
void ASFVWatchman::BeginPlay()
{
    Super::BeginPlay();
    const auto Part=[this](FString Name, int32 Parent, FVector Offset)
    {
        auto* Mesh=NewObject<UStaticMeshComponent>(this);
        Mesh->SetupAttachment(Parent<0 ? GetRootComponent() : Parts[Parent].Get());
        Mesh->SetRelativeLocation(Offset);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Mesh->SetCanEverAffectNavigation(false);
        const FString Path=TEXT("/Game/SFV/R17/Meshes/SM_Warden")+Name+TEXT(".SM_Warden")+Name;
        Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));
        Mesh->RegisterComponent();
        Parts.Add(Mesh);
    };
    Part(TEXT("Torso"),-1,{0,0,2});
    Part(TEXT("Head"),0,{9,0,68});
    for (int32 Side=0; Side<2; ++Side)
    {
        const double S=Side ? 1. : -1.;
        const FString End=Side ? TEXT("R") : TEXT("L");
        Part(TEXT("Arm")+End,0,{4,S*25,57});
        Part(TEXT("Hand")+End,2+Side*4,{0,S*5,-36});
        Part(TEXT("Leg")+End,0,{0,S*11,0});
        Part(TEXT("Boot")+End,4+Side*4,{3,0,-47});
        auto* Point=NewObject<USFVUsePoint>(this);
        Point->SetAbsolute(true,true,true);
        Point->SetWorldLocationAndRotation(FVector(Side?1270:260,-806,145),FRotator(0,90,0));
        Point->bDimFlashlight=true;
        Point->OnUsed.AddDynamic(this,&ThisClass::Switch);
        Point->RegisterComponent();
        Panels.Add(Point);
    }
    for (FString Clip : {TEXT("Breath"),TEXT("Alarm"),TEXT("Step1"),TEXT("Step2"),TEXT("Step3"),TEXT("Step4")})
        Effects.Add(LoadObject<USoundBase>(nullptr,*(TEXT("/Game/SFV/R17/Audio/SW_")+Clip+TEXT(".SW_")+Clip)));
}
int32 ASFVWatchman::Power() const { return Circuit->State.Values.FindRef(TEXT("Breakers")); }
bool ASFVWatchman::CanTransmit(APlayerController* User)
{
    auto* Guard=Find(User->GetWorld());
    if (!Guard || Guard->Power()==3) return true;
    if (auto* PC=Cast<ASFVPlayerController>(User)) PC->ShowNotice(Guard->Objective());
    return false;
}
void ASFVWatchman::Switch(USFVUsePoint* Point, APlayerController* User)
{
    auto* PC=Cast<ASFVPlayerController>(User);
    auto* Radio=User->FindComponentByClass<USFVReceiverComponent>();
    auto* Pawn=User->GetPawn<ASFVCharacter>();
    if (!Radio || !Pawn || !PC || Radio->GetSession().GetPhase()!=ESFVPhase::Transmit) return;
    const int32 I=Point==Panels[0] ? 0 : 1;
    if (!Pawn->IsNightVisionOn() || !Radio->GetSession().IsOn() || Radio->GetSession().GetFrequency()!=(I?846:838))
    {
        PC->ShowNotice(LOCTEXT("Scan","N  Сканировать щит     ПКМ  Декодер     Колесо  Частота"));
        return;
    }
    Circuit->State.Values.Add(TEXT("Breakers"),Power() | (1<<I));
    PC->ShowNotice(I ? LOCTEXT("B","Ввод Б замкнут") : LOCTEXT("A","Ввод А замкнут"));
    Sound(2,Point->GetComponentLocation());
    GetWorld()->GetSubsystem<USFVNoiseSubsystem>()->ReportNoise(Point->GetComponentLocation(),1.f,Pawn);
}
FText ASFVWatchman::Objective() const
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto* R=PC ? PC->FindComponentByClass<USFVReceiverComponent>() : nullptr;
    if (!R || R->GetSession().GetPhase()!=ESFVPhase::Transmit) return {};
    if (Power()==3) return LOCTEXT("Send","Архив 02    /    Настройте 84,4 МГц и передайте запись");
    return Power() & 1 ? LOCTEXT("ToB","Щитовая    /    Найдите ввод Б за стойками. Сканируйте через N")
        : LOCTEXT("ToA","Щитовая слева от входа    /    Найдите ввод А. Сканируйте через N");
}
FText ASFVWatchman::Threat() const
{
    if (bChasing) return LOCTEXT("Run","Вас заметили    /    Shift   Бегите за угол и погасите фонарь");
    if (Brain->bViolation && Brain->Intent==ESFVIntent::Investigate) return LOCTEXT("Noise","Смотритель слышит шум");
    return {};
}
void ASFVWatchman::Sound(int32 Index,FVector At)
{
    FSFVSoundEvent Event;
    Event.Clip=Effects[Index];
    Event.Gain=Index==1?.46f:.62f;
    GetWorld()->GetSubsystem<USFVAudioSubsystem>()->Emit(Event,At,this);
}
bool ASFVWatchman::Clear(FVector To) const
{
    FCollisionQueryParams Params(SCENE_QUERY_STAT(R17Walk),false,this);
    Params.AddIgnoredActor(GetWorld()->GetFirstPlayerController()->GetPawn());
    To.Z=96;
    return !GetWorld()->SweepTestByChannel(GetActorLocation(),To,FQuat::Identity,ECC_Visibility,
        FCollisionShape::MakeCapsule(26,87),Params);
}
void ASFVWatchman::Tick(float Delta)
{
    Super::Tick(Delta);
    auto* PC=Cast<ASFVPlayerController>(GetWorld()->GetFirstPlayerController());
    auto* Pawn=PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    auto* Radio=PC ? PC->FindComponentByClass<USFVReceiverComponent>() : nullptr;
    if (!Pawn || !Radio || Panels.Num()!=2) return;
    const auto Phase=Radio->GetSession().GetPhase();
    const bool bLive=Phase>=ESFVPhase::Transmit && Phase<ESFVPhase::Silence;
    for (int32 I=0; I<2; ++I)
    {
        Panels[I]->bEnabled=Phase==ESFVPhase::Transmit && !(Power()&(1<<I));
        Panels[I]->Prompt=!Pawn->IsNightVisionOn() ? LOCTEXT("IR","Щит    /    N   Сканировать")
            : I ? LOCTEXT("FuseB","Ввод Б   /   ПКМ и колесо   84,6 МГц") : LOCTEXT("FuseA","Ввод А   /   ПКМ и колесо   83,8 МГц");
    }
    Cooldown=FMath::Max(0.f,Cooldown-Delta);
    Grace-=Delta;
    if (Cooldown<=0.f && PC->WasInputKeyJustPressed(EKeys::Q))
    {
        FVector Eye; FRotator Rot;
        PC->GetPlayerViewPoint(Eye,Rot);
        FVector End=Eye+Rot.Vector()*800;
        FHitResult Hit;
        if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,End,ECC_Visibility,FCollisionQueryParams(NAME_None,false,Pawn)))
            End=Hit.Location-Rot.Vector()*40;
        Sound(3,End);
        GetWorld()->GetSubsystem<USFVNoiseSubsystem>()->ReportNoise(End,2.f,Pawn);
        Cooldown=9;
    }
    const FVector Here=GetActorLocation(), Player=Pawn->GetActorLocation();
    const double Dist=FVector::Dist2D(Here,Player);
    Brain->bViolation=bLive && Grace<=0.f && (Pawn->IsFlashlightOn() || Radio->GetSession().IsOn() || Dist<205);
    Brain->SightRange=Pawn->IsFlashlightOn()?1140.f:478.f;
    const bool bSeen=bLive && Brain->Intent==ESFVIntent::Intercept && Grace<=0.f;
    if (bSeen && !bChasing) Sound(1,Here);
    bChasing=bSeen;
    if (!bLive) return;
    Breath-=Delta;
    if (Breath<=0.f) { Sound(0,Here); Breath=7.4f; }
    if (Dist<77 && Grace<=0.f && Clear(Player))
    {
        Pawn->SetActorLocation({0,0,96});
        Pawn->SetFlashlightOn(false);
        PC->SetControlRotation(FRotator::ZeroRotator);
        PC->ShowNotice(LOCTEXT("Reset","Потеря сигнала    /    Прогресс сохранён. Отвлеките его клавишей Q"),4);
        SetActorLocation({1550,0,96});
        Grace=9;
        Patrol=0;
        return;
    }
    static const FVector Nodes[]={{1560,0,96},{1560,-670,96},{0,-670,96},{0,0,96}};
    FVector Goal=Nodes[Patrol];
    if (Brain->Intent!=ESFVIntent::Duty && Grace<=0)
    {
        Goal=Brain->Destination;
        Goal.Z=96;
    }
    else if (FVector::Dist2D(Here,Goal)<35) Goal=Nodes[Patrol=(Patrol+1)%4];
    if (!Clear(Goal))
    {
        double Best=MAX_dbl;
        FVector Via=Here;
        for (const auto& Node:Nodes)
        {
            const double Cost=FVector::Dist(Goal,Node)+.35*FVector::Dist(Here,Node);
            if (Cost<Best && FVector::Dist(Here,Node)>30 && Clear(Node)) { Via=Node; Best=Cost; }
        }
        Goal=Via;
    }
    FVector Step=(Goal-Here).GetClampedToMaxSize((bChasing?345.:115.)*Delta);
    if (Step.SizeSquared()>.01)
    {
        SetActorLocation(Here+Step);
        SetActorRotation(FMath::RInterpTo(GetActorRotation(),Step.Rotation(),Delta,6.f));
        const int32 Old=FMath::FloorToInt(Gait/UE_PI);
        Gait+=float(Step.Size())*.048f;
        if (Old!=FMath::FloorToInt(Gait/UE_PI)) Sound(2+(Old%4),Here);
    }
    const float Swing=Step.IsNearlyZero()?0.f:FMath::Sin(Gait)*(bChasing?31.f:18.f);
    Parts[1]->SetRelativeRotation(FRotator(-8,12.f*FMath::Sin(GetWorld()->GetTimeSeconds()),-8));
    for (int32 I=2; I<10; I+=4)
    {
        const float Angle=I==2?Swing:-Swing;
        Parts[I]->SetRelativeRotation(FRotator(-Angle,0,0));
        Parts[I+1]->SetRelativeRotation(FRotator(15,0,0));
        Parts[I+2]->SetRelativeRotation(FRotator(Angle,0,0));
        Parts[I+3]->SetRelativeRotation(FRotator(-FMath::Max(0.f,Angle),0,0));
    }
}
#undef LOCTEXT_NAMESPACE
