#include "SFVChapterSlide.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "SFVChapterMode.h"

#define LOCTEXT_NAMESPACE "SFVChapterSlide"

namespace SFVSlide
{
    // The assembly is recessed in the static guide wall. Static geometry also
    // enters some overlap queries as kinematic bodies, so check component mobility.
    bool IsBlocked(const UBoxComponent* Leaf, FVector Center, FVector Half, const APawn* Ignore = nullptr)
    {
        FCollisionQueryParams Query(SCENE_QUERY_STAT(SFVSlide), false, Leaf->GetOwner());
        if (Ignore) Query.AddIgnoredActor(Ignore);
        TArray<FOverlapResult> Hits;
        if (!Leaf->GetWorld()->OverlapMultiByChannel(Hits, Center, Leaf->GetComponentQuat(), Leaf->GetCollisionObjectType(),
            FCollisionShape::MakeBox(Half), Query, FCollisionResponseParams(Leaf->GetCollisionResponseToChannels())))
            return false;
        for (const auto& Hit : Hits)
        {
            const auto* Part = Hit.GetComponent();
            if (!Hit.bBlockingHit || !Part || Part->Mobility == EComponentMobility::Static) continue;
            UE_LOG(LogTemp, Verbose, TEXT("Slide %s blocked by %s"), *Leaf->GetName(), *Part->GetPathName());
            return true;
        }
        return false;
    }
}

bool USFVChapterSlideState::Capture(FSFVStateRecord& Out) const
{
    const auto* Slide = Cast<ASFVChapterSlide>(GetOwner());
    return Slide && !Slide->IsStopped() && !Slide->IsActorTickEnabled()
        && Slide->IsActive() == Slide->IsOpen() && Super::Capture(Out);
}

bool USFVChapterSlideState::CanRestoreAt(const FSFVStateRecord& Record, const FVector& Location, const APawn* Player) const
{
    // Do not write or restore a capsule in the swept threshold, even if the opening is clear now.
    const auto* Capsule = Player ? Cast<UCapsuleComponent>(Player->GetRootComponent()) : nullptr;
    const auto* Slide = Cast<ASFVChapterSlide>(GetOwner());
    if (!Capsule || !Slide || !CanApply(Record)) return false;
    const FVector Offset = GetOwner()->GetActorTransform().InverseTransformPosition(Location).GetAbs();
    const double Radius = Capsule->GetScaledCapsuleRadius();
    if (Offset.X <= 5. + Radius && Offset.Y <= 190. + Radius) return false;

    // Check the threshold and both destination pockets. Ignore the live player only
    // after checking the future pose above. Fixed jambs are part of the slide guides.
    const auto Clear = [Slide, Player](const UBoxComponent* Leaf, FVector Center, FVector Half)
    {
        return !SFVSlide::IsBlocked(Leaf, Slide->GetActorTransform().TransformPosition(Center), Half, Player);
    };
    const bool bOpen = Record.Values.FindRef(TEXT("Active")) != 0;
    if (!Clear(Slide->Right, {0,0,110}, {5,60,109.75})) return false;
    if (!bOpen) return true;
    if (!Slide->Left->IsCollisionEnabled())
        return Clear(Slide->Right, {0,130,67}, Slide->Right->GetScaledBoxExtent());
    return Clear(Slide->Left, {0,-93,110}, Slide->Left->GetScaledBoxExtent())
        && Clear(Slide->Right, {0,93,110}, Slide->Right->GetScaledBoxExtent());
}

ASFVChapterSlide::ASFVChapterSlide(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer.SetDefaultSubobjectClass<USFVChapterSlideState>(TEXT("State")))
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    bOneShot = true;
    Left = CreateDefaultSubobject<UBoxComponent>(TEXT("Left"));
    Right = CreateDefaultSubobject<UBoxComponent>(TEXT("Right"));
    for (auto* Leaf : {Left.Get(), Right.Get()})
    {
        Leaf->SetupAttachment(GetRootComponent());
        Leaf->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
        Leaf->SetGenerateOverlapEvents(false);
        Leaf->CanCharacterStepUpOn = ECB_No;
    }
}

void ASFVChapterSlide::Setup(bool bLift)
{
    bPair = bLift;
    Left->SetBoxExtent({3,30,109.75});
    if (!bPair) Left->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Right->SetBoxExtent(bPair ? FVector(3,30,109.75) : FVector(4,60,19.5));
    if (bPair && State->PersistentId == SFVChapter::Lift)
    {
        Stop = NewObject<USFVUsePoint>(this, TEXT("Stop"));
        Stop->ComponentTags.Add(TEXT("Ch01.Lift.Stop"));
        Stop->SetupAttachment(GetRootComponent());
        Stop->SetRelativeLocationAndRotation({-42,108,101}, FRotator(0,180,0));
        Stop->Reach = 200.f;
        Stop->MinCosine = Point->MinCosine;
        Stop->Prompt = LOCTEXT("Stop", "Нажать стоп");
        Stop->RegisterComponent();
        // With a late stop the leaves alone leave a gap wider than the player.
        // A low mechanical interlock remains across the sill until full travel.
        SafetyBar = NewObject<UBoxComponent>(this, TEXT("SafetyBar"));
        SafetyBar->SetupAttachment(GetRootComponent());
        SafetyBar->InitBoxExtent({3,60,9});
        SafetyBar->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
        SafetyBar->SetGenerateOverlapEvents(false);
        SafetyBar->CanCharacterStepUpOn = ECB_No;
        SafetyBar->RegisterComponent();
    }
    OnChanged.AddDynamic(this, &ThisClass::OnSlideChanged);
    SetTravel(0.f);
}

bool ASFVChapterSlide::IsActionAvailable(const USFVUsePoint* Target) const
{
    if (Stop && Target == Stop) return Stop->bEnabled && !IsOpen();
    return !bStopped && Super::IsActionAvailable(Target);
}

FText ASFVChapterSlide::ActionHint(const USFVUsePoint* Target) const
{
    if (Stop && Target == Stop)
        return bStopped ? LOCTEXT("Release", "Снять стоп") : Stop->Prompt;
    if (bStopped && Target == Point) return LOCTEXT("Locked", "Сначала снимите стоп");
    return Super::ActionHint(Target);
}

bool ASFVChapterSlide::PerformAction(USFVUsePoint* Target, APlayerController* User)
{
    if (!Stop || Target != Stop) return Super::PerformAction(Target, User);
    if (!IsActionAvailable(Target) || GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(User) != Stop)
        return false;

    bStopped = !bStopped;
    SetActorTickEnabled(!bStopped && IsActive());
    Stop->OnUsed.Broadcast(Stop, User);
    return true;
}

void ASFVChapterSlide::OnSlideChanged(bool bActive, bool bRestoring)
{
    if (bRestoring) bStopped = false;
    SetActorTickEnabled(bActive && !bRestoring);
    if (bRestoring || !bActive) SetTravel(bActive ? 1.f : 0.f);
}

void ASFVChapterSlide::SetTravel(float Value)
{
    Travel = Value;
    if (Stop) Stop->bEnabled = !IsOpen();
    if (SafetyBar)
    {
        SafetyBar->SetRelativeLocation({0,0,IsOpen() ? -14. : 84.});
        SafetyBar->SetCollisionEnabled(IsOpen() ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryOnly);
    }
    if (bPair)
    {
        const double Offset = 30. + 63. * Travel;
        Left->SetRelativeLocation({0,-Offset,110});
        Right->SetRelativeLocation({0,Offset,110});
    }
    else Right->SetRelativeLocation({0,130. * Travel,67});
}

bool ASFVChapterSlide::IsTravelBlocked(float Next) const
{
    // Both leaves slide into fixed wall pockets. Test movable blockers over the
    // complete translated volume of each leaf before advancing either one.
    const double HalfStep = 63. * (Next - Travel) * .5;
    for (const auto* Leaf : {Left.Get(), Right.Get()})
    {
        const double Side = Leaf == Right.Get() ? 1. : -1.;
        const FVector Center = Leaf->GetComponentLocation() + GetActorRightVector() * (Side * HalfStep);
        const FVector Extent = Leaf->GetScaledBoxExtent() + FVector(0., HalfStep, 0.);
        if (SFVSlide::IsBlocked(Leaf, Center, Extent)) return true;
    }
    return false;
}

void ASFVChapterSlide::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bStopped) return;
    const float Next = FMath::Min(1.f, Travel + DeltaSeconds / (bPair ? 1.2f : .8f));
    if (Stop && IsTravelBlocked(Next))
    {
        bStopped = true;
        SetActorTickEnabled(false);
        return;
    }
    SetTravel(Next);
    if (IsOpen()) SetActorTickEnabled(false);
}

#undef LOCTEXT_NAMESPACE
