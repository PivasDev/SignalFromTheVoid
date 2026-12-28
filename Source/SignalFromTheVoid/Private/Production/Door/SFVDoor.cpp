#include "SFVDoor.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Production/Power/SFVPowerPanel.h"

#define LOCTEXT_NAMESPACE "SFVDoor"

namespace SFVDoor
{
    const FName OpenKey(TEXT("Open"));
    const FVector ClosedCenter(0., 55., 105.);
    constexpr float Swing = 90.f;
    constexpr float TravelSeconds = 1.2f;

    FQuat Rotation(float Angle)
    {
        return FQuat(FVector::UpVector, FMath::DegreesToRadians(Angle));
    }
}

USFVDoorState::USFVDoorState()
{
    State.Values.Add(SFVDoor::OpenKey, 0);
}

bool USFVDoorState::Capture(FSFVStateRecord& Out) const
{
    const auto* Door = Cast<ASFVDoor>(GetOwner());
    if (!Door || Door->IsMoving() || Door->IsObstructed()) return false;
    Out.Values.Reset();
    Out.Values.Add(SFVDoor::OpenKey, Door->IsOpen() ? 1 : 0);
    return true;
}

bool USFVDoorState::CanApply(const FSFVStateRecord& Record) const
{
    const int32* Open = Record.Values.Find(SFVDoor::OpenKey);
    return Record.Values.Num() == 1 && Open && (*Open == 0 || *Open == 1);
}

bool USFVDoorState::CanRestoreAt(const FSFVStateRecord& Record, const FVector& Location, const APawn* Player) const
{
    const auto* Door = Cast<ASFVDoor>(GetOwner());
    if (!Door || !Player || !CanApply(Record)) return false;
    const float Target = Record.Values.FindChecked(SFVDoor::OpenKey) ? SFVDoor::Swing : 0.f;
    return !Door->IsBlocked(Target, 0.f, Player, &Location);
}

const UPrimitiveComponent* USFVDoorState::RestoredCollider() const
{
    const auto* Door = Cast<ASFVDoor>(GetOwner());
    return Door ? Door->Leaf.Get() : nullptr;
}

void USFVDoorState::ApplyRecord(const FSFVStateRecord& Record)
{
    if (auto* Door = Cast<ASFVDoor>(GetOwner()); Door && CanApply(Record))
        Door->SetRest(Record.Values.FindChecked(SFVDoor::OpenKey) != 0);
}

ASFVDoor::ASFVDoor()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Hinge")));

    Leaf = CreateDefaultSubobject<UBoxComponent>(TEXT("Leaf"));
    Leaf->SetupAttachment(GetRootComponent());
    Leaf->SetRelativeLocation(SFVDoor::ClosedCenter);
    // Leave 2.5 mm at the floor and header to avoid treating contact as penetration.
    Leaf->InitBoxExtent(FVector(3., 55., 104.75));
    Leaf->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
    Leaf->SetGenerateOverlapEvents(false);
    Leaf->CanCharacterStepUpOn = ECB_No;

    Front = CreateDefaultSubobject<USFVUsePoint>(TEXT("Front"));
    Rear = CreateDefaultSubobject<USFVUsePoint>(TEXT("Rear"));
    for (auto* Point : {Front.Get(), Rear.Get()})
    {
        Point->SetupAttachment(GetRootComponent());
        Point->Reach = 200.f;
        Point->MinCosine = .97f;
    }
    Front->SetRelativeLocation(FVector(10., 119., 120.));
    Rear->SetRelativeLocationAndRotation(FVector(-10., 119., 120.), FRotator(0., 180., 0.));
    State = CreateDefaultSubobject<USFVDoorState>(TEXT("State"));
}

void ASFVDoor::BeginPlay()
{
    Super::BeginPlay();
    State->ApplyRecord(State->State);
}

void ASFVDoor::SetPowered(bool bHasPower)
{
    LightCircuit.Reset();
    bStandalonePower = bHasPower;
}

bool ASFVDoor::ConnectLightCircuit(ASFVPowerPanel* Panel)
{
    if (!IsValid(Panel) || Panel->GetWorld() != GetWorld()) return false;
    LightCircuit = Panel;
    bStandalonePower = false;
    return true;
}

bool ASFVDoor::IsPowered() const
{
    // All parts are applied before notifications. Never depend on which listener runs first.
    if (const auto* Panel = LightCircuit.Get()) return Panel->HasLightPower();
    return bStandalonePower;
}

bool ASFVDoor::IsMoving() const
{
    return Phase == ESFVDoorPhase::Opening || Phase == ESFVDoorPhase::Closing;
}

bool ASFVDoor::IsObstructed() const
{
    return Phase == ESFVDoorPhase::BlockedOpening || Phase == ESFVDoorPhase::BlockedClosing;
}

bool ASFVDoor::IsActionAvailable(const USFVUsePoint* Point) const
{
    if ((Point != Front && Point != Rear) || !IsValid(Point) || !Point->bEnabled
        || State->PersistentId.IsNone() || IsMoving()) return false;
    // The strike protects the closed entrance only. Losing power never traps someone inside.
    return Point == Rear || IsPowered() || Angle > 0.f;
}

FText ASFVDoor::ActionHint(const USFVUsePoint* Point) const
{
    if (IsMoving()) return LOCTEXT("Moving", "Дверь движется");
    if (!IsActionAvailable(Point)) return LOCTEXT("Locked", "Замок обесточен");
    if (Phase == ESFVDoorPhase::BlockedClosing && Point == Front)
        return LOCTEXT("RetryClose", "Помеха · повторить закрытие");
    if (IsObstructed()) return LOCTEXT("RetryOpen", "Помеха · открыть дверь");
    if (IsOpen()) return LOCTEXT("Close", "Закрыть дверь");
    if (!IsPowered()) return LOCTEXT("Emergency", "Открыть вручную изнутри");
    return LOCTEXT("Open", "Открыть дверь");
}

bool ASFVDoor::PerformAction(USFVUsePoint* Point, APlayerController* User)
{
    if (!IsActionAvailable(Point)) return false;
    const bool bClose = IsOpen() || (Phase == ESFVDoorPhase::BlockedClosing && Point == Front);
    Phase = bClose ? ESFVDoorPhase::Closing : ESFVDoorPhase::Opening;
    SetActorTickEnabled(true);
    Point->OnUsed.Broadcast(Point, User);
    return true;
}

void ASFVDoor::MoveLeaf(float NewAngle)
{
    Angle = NewAngle;
    const FQuat Turn = SFVDoor::Rotation(Angle);
    Leaf->SetRelativeLocationAndRotation(Turn.RotateVector(SFVDoor::ClosedCenter), Turn);
}

void ASFVDoor::SetRest(bool bOpen)
{
    SetActorTickEnabled(false);
    Phase = bOpen ? ESFVDoorPhase::Open : ESFVDoorPhase::Closed;
    State->State.Values.Add(SFVDoor::OpenKey, bOpen ? 1 : 0);
    MoveLeaf(bOpen ? SFVDoor::Swing : 0.f);
}

bool ASFVDoor::IsBlocked(float AtAngle, float Padding, const APawn* IgnoredPlayer, const FVector* FutureLocation) const
{
    const FQuat Turn = SFVDoor::Rotation(AtAngle);
    const FQuat Orientation = GetActorQuat() * Turn;
    const FVector Center = GetActorTransform().TransformPosition(Turn.RotateVector(SFVDoor::ClosedCenter));
    const FVector Extent = Leaf->GetScaledBoxExtent() + FVector(Padding, Padding, 0.);
    FCollisionQueryParams Query(SCENE_QUERY_STAT(SFVDoor), false, this);
    if (IgnoredPlayer)
    {
        // On restore the player will occupy the saved pose, not their current one.
        Query.AddIgnoredActor(IgnoredPlayer);
        const auto* Capsule = Cast<UCapsuleComponent>(IgnoredPlayer->GetRootComponent());
        if (!Capsule || !FutureLocation) return true;
        const FVector Local = Orientation.UnrotateVector(*FutureLocation - Center).GetAbs();
        const double Segment = Capsule->GetScaledCapsuleHalfHeight_WithoutHemisphere();
        const FVector Distance = (Local - Extent - FVector(0., 0., Segment)).ComponentMax(FVector::ZeroVector);
        if (Distance.SizeSquared() <= FMath::Square(Capsule->GetScaledCapsuleRadius())) return true;
    }
    return GetWorld()->OverlapBlockingTestByChannel(Center, Orientation, Leaf->GetCollisionObjectType(),
        FCollisionShape::MakeBox(Extent), Query, FCollisionResponseParams(Leaf->GetCollisionResponseToChannels()));
}

void ASFVDoor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!IsMoving()) return;
    const bool bOpening = Phase == ESFVDoorPhase::Opening;
    const float Target = bOpening ? SFVDoor::Swing : 0.f;
    const float End = FMath::FInterpConstantTo(Angle, Target, DeltaSeconds, SFVDoor::Swing / SFVDoor::TravelSeconds);
    const float Start = Angle;
    const int32 Steps = FMath::CeilToInt(FMath::Abs(End - Start));
    // A translation sweep misses rotation. Bound each <= 1 degree arc by a box
    // at its midpoint, enlarged by the maximum travel from there to either end.
    for (int32 Index = 1; Index <= Steps; ++Index)
    {
        const float Next = Index == Steps ? End : FMath::Lerp(Start, End, float(Index) / Steps);
        const float HalfRadians = FMath::DegreesToRadians(FMath::Abs(Next - Angle) * .5f);
        const float Padding = 111.f * HalfRadians * float(GetActorScale3D().GetAbsMax());
        if (IsBlocked((Angle + Next) * .5f, Padding))
        {
            Phase = bOpening ? ESFVDoorPhase::BlockedOpening : ESFVDoorPhase::BlockedClosing;
            SetActorTickEnabled(false);
            return;
        }
        MoveLeaf(Next);
    }
    if (Angle == Target) SetRest(bOpening);
}

#undef LOCTEXT_NAMESPACE
