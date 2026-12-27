#include "SFVArrivalMode.h"
#include "SFVUsePoint.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#define LOCTEXT_NAMESPACE "ArrivalControls"

ASFVArrivalControls::ASFVArrivalControls()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("FixedPoints")));
    Open=CreateDefaultSubobject<USFVUsePoint>(TEXT("Open"));
    Stop=CreateDefaultSubobject<USFVUsePoint>(TEXT("Stop"));
    Radio=CreateDefaultSubobject<USFVUsePoint>(TEXT("Radio"));
    Latch=CreateDefaultSubobject<USFVUsePoint>(TEXT("Latch"));
    for (USFVUsePoint* P : {Open.Get(),Stop.Get(),Radio.Get(),Latch.Get()})
    {
        P->SetupAttachment(GetRootComponent());
        P->Reach=200;
        P->MinCosine=.97f;
        P->bTwoSided=false;
    }
}
void ASFVArrivalControls::BeginPlay()
{
    Super::BeginPlay();
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        if (!It->ActorHasTag("Rig")) continue;
        const FName K=It->Tags[0];
        check(!Parts.Contains(K));
        Parts.Add(K,*It);
        Rest.Add(K,It->GetActorTransform());
    }
    auto Link=[this](USFVUsePoint* Point,FName Part,FName Socket)
    {
        auto* C=Parts.FindChecked(Part)->GetStaticMeshComponent();
        check(C->DoesSocketExist(Socket));
        Point->SetWorldTransform(C->GetSocketTransform(Socket));
        UE_LOG(LogTemp,Display,TEXT("ARRIVAL socket %s %s yaw=%.1f reach=%.0f cos=%.2f"),*Socket.ToString(),
               *Point->GetComponentLocation().ToString(),Point->GetComponentRotation().Yaw,Point->Reach,Point->MinCosine);
    };
    Link(Open,"LiftConsole","UseOpen");
    Link(Stop,"LiftConsole","UseStop");
    Link(Radio,"ArrivalRadio","UseRadio");
    Link(Latch,"LatchBed","UseLatch");
    Pose(0,0);
}
bool ASFVArrivalControls::Occupied() const
{
    FCollisionQueryParams Q(SCENE_QUERY_STAT(ArrivalGuard),false);
    return GetWorld()->OverlapAnyTestByObjectType({195,0,111},FQuat::Identity,
        FCollisionObjectQueryParams(ECC_Pawn),FCollisionShape::MakeBox(FVector(23,64,109)),Q);
}
bool ASFVArrivalControls::IsActionAvailable(const USFVUsePoint* P) const
{
    if (P==Open) return !bStopped && (!bWantOpen || !Occupied());
    if (P==Latch) return !bUnlocked;
    return P==Stop || (P==Radio && Call<=0);
}
FText ASFVArrivalControls::ActionHint(const USFVUsePoint* P) const
{
    if (P==Stop) return bStopped?LOCTEXT("Reset","Снять аварийный стоп"):LOCTEXT("Stop","Аварийный стоп");
    if (P==Open)
    {
        if (bStopped) return LOCTEXT("Locked","Сначала снимите аварийный стоп");
        if (bWantOpen && Occupied()) return LOCTEXT("Beam","Освободите порог");
        return bWantOpen?LOCTEXT("Close","Закрыть створки"):LOCTEXT("Open","Открыть створки");
    }
    if (P==Latch) return bUnlocked?LOCTEXT("Clear","Проход открыт"):LOCTEXT("Latch","Отвести засов");
    return Call>0?LOCTEXT("Active","Линия активна"):LOCTEXT("Line","Проверить связь");
}
bool ASFVArrivalControls::PerformAction(USFVUsePoint* P,APlayerController* User)
{
    if (!IsActionAvailable(P)) return false;
    if (P==Open) { bWantOpen=!bWantOpen; Button=.31f; }
    if (P==Stop) bStopped=!bStopped;
    if (P==Radio) Call=3.2f;
    if (P==Latch) bUnlocked=true;
    // A latched stop may enter the idle fast path on the very next frame.
    Pose(Opening,Release);
    return true;
}
void ASFVArrivalControls::Pose(float Fraction,float Slide)
{
    Opening=Fraction;
    Release=Slide;
    auto Move=[this](FName K,FVector Local,float Roll=0.f)
    {
        const FTransform& R=Rest.FindChecked(K);
        const FVector P=R.TransformPosition(Local);
        const FQuat Q=R.GetRotation()*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Roll));
        auto* A=Parts.FindChecked(K).Get();
        if (!A->GetActorLocation().Equals(P,.001) || !A->GetActorQuat().Equals(Q,.00001))
            A->SetActorLocationAndRotation(P,Q);
    };
    const float Travel=FMath::SmoothStep(0.f,1.f,Fraction);
    for (FName K : {FName("LiftLeft"),FName("LiftRight")})
        Move(K,Parts.FindChecked(K)->GetStaticMeshComponent()->GetSocketTransform("Open",RTS_Component).GetLocation()*Travel);
    Move("LiftMushroom",{bStopped?-1.8:0.,0,0});
    Move("LiftKey",{-FMath::Min(.9,Button*6.),0,0});
    Move("RadioKey",{-FMath::Min(1.2,Call*5.),0,0});
    Move("RadioNeedle",FVector::ZeroVector,Call>0?16+16*FMath::Sin(11*Call)+5*FMath::Sin(28*Call):-37);
    const float K=FMath::SmoothStep(.06f,.39f,Slide);
    Move("LatchRod",{0,-11*K,0});
    Move("LatchKnob",{0,-11*K,0},-25*FMath::Sin(K*PI));
    Move("LandingBar",{0,130*FMath::SmoothStep(.33f,1.f,Slide),0});
}
void ASFVArrivalControls::Advance(float Dt)
{
    if (bStopped && Button==0 && Call==0 && Release==(bUnlocked?1.f:0.f)) return;
    if (!bWantOpen && Opening>0 && Occupied()) bWantOpen=true;
    const float Desired=bWantOpen?1.f:0.f;
    if (Button==0 && Call==0 && Opening==Desired && Release==(bUnlocked?1.f:0.f)) return;
    Button=FMath::Max(0.f,Button-Dt);
    Call=FMath::Max(0.f,Call-Dt);
    Pose(bStopped?Opening:FMath::FInterpConstantTo(Opening,Desired,Dt,.68f),
        FMath::FInterpConstantTo(Release,bUnlocked?1.f:0.f,Dt,.76f));
}
#undef LOCTEXT_NAMESPACE
