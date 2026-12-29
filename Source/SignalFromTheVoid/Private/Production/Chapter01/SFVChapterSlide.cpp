#include "SFVChapterSlide.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/CollisionProfile.h"
#include "GameFramework/Pawn.h"

bool USFVChapterSlideState::Capture(FSFVStateRecord& Out) const
{
    return !GetOwner()->IsActorTickEnabled() && Super::Capture(Out);
}

bool USFVChapterSlideState::CanRestoreAt(const FSFVStateRecord& Record, const FVector& Location, const APawn* Player) const
{
    // Do not write or restore a capsule in the swept threshold, even if the opening is clear now.
    const auto* Capsule = Player ? Cast<UCapsuleComponent>(Player->GetRootComponent()) : nullptr;
    if (!Capsule || !CanApply(Record)) return false;
    const FVector Offset = GetOwner()->GetActorTransform().InverseTransformPosition(Location).GetAbs();
    const double Radius = Capsule->GetScaledCapsuleRadius();
    return Offset.X > 5. + Radius || Offset.Y > 190. + Radius;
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
    OnChanged.AddDynamic(this, &ThisClass::OnSlideChanged);
    SetTravel(0.f);
}

void ASFVChapterSlide::OnSlideChanged(bool bActive, bool bRestoring)
{
    SetActorTickEnabled(bActive && !bRestoring);
    if (bRestoring || !bActive) SetTravel(bActive ? 1.f : 0.f);
}

void ASFVChapterSlide::SetTravel(float Value)
{
    Travel = Value;
    if (bPair)
    {
        const double Offset = 30. + 63. * Travel;
        Left->SetRelativeLocation({0,-Offset,110});
        Right->SetRelativeLocation({0,Offset,110});
    }
    else Right->SetRelativeLocation({0,130. * Travel,67});
}

void ASFVChapterSlide::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    SetTravel(FMath::Min(1.f, Travel + DeltaSeconds / (bPair ? 1.2f : .8f)));
    if (IsOpen()) SetActorTickEnabled(false);
}
