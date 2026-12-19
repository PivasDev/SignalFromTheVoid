#include "SFVEnemyComponent.h"

#include "AIController.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

void USFVNoiseSubsystem::ReportNoise(FVector Location, float Loudness, AActor* Source)
{
    if (!Location.ContainsNaN() && FMath::IsFinite(Loudness) && Loudness > 0.f)
        OnNoise.Broadcast(Location, Loudness, Source);
}

USFVEnemyComponent::USFVEnemyComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickInterval = .2f;
}

void USFVEnemyComponent::BeginPlay()
{
    Super::BeginPlay();
    Home = Destination = GetOwner()->GetActorLocation();
    GetWorld()->GetSubsystem<USFVNoiseSubsystem>()->OnNoise.AddUObject(this, &ThisClass::Hear);
}

void USFVEnemyComponent::EndPlay(const EEndPlayReason::Type Reason)
{
    if (auto* Sounds = GetWorld()->GetSubsystem<USFVNoiseSubsystem>())
        Sounds->OnNoise.RemoveAll(this);
    Super::EndPlay(Reason);
}

void USFVEnemyComponent::Hear(FVector Location, float Loudness, const AActor* Source)
{
    if (Source == GetOwner() || Intent == ESFVIntent::Intercept || !IsComponentTickEnabled()) return;
    if (FVector::Distance(GetOwner()->GetActorLocation(), Location) > HearingRange * Loudness) return;
    Memory = MemorySeconds;
    Decide(ESFVIntent::Investigate, Location);
}

bool USFVEnemyComponent::Sees(const AActor* Subject) const
{
    if (!IsValid(Subject) || Subject == GetOwner()) return false;
    FVector Eye;
    FRotator Rotation;
    GetOwner()->GetActorEyesViewPoint(Eye, Rotation);
    const FVector Point = Subject->GetActorLocation();
    const FVector Offset = Point - Eye;
    if (Offset.SizeSquared() > FMath::Square(SightRange)
        || Rotation.Vector().Dot(Offset.GetSafeNormal()) < FMath::Cos(FMath::DegreesToRadians(HalfAngle))) return false;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(SFVEnemySight), false, GetOwner());
    Params.AddIgnoredActor(Subject);
    return !GetWorld()->LineTraceTestByChannel(Eye, Point, ECC_Visibility, Params);
}

void USFVEnemyComponent::Decide(ESFVIntent Next, FVector Goal)
{
    // Do not cancel and reissue a movement request every sense tick.
    if (Intent == Next && Destination.Equals(Goal, 15.)) return;
    Intent = Next;
    Destination = Goal;
    if (bNavigate)
    {
        auto* Pawn = Cast<APawn>(GetOwner());
        if (auto* AI = Pawn ? Cast<AAIController>(Pawn->GetController()) : nullptr)
            AI->MoveToLocation(Goal, AcceptanceRadius, true, true, true);
    }
    OnDecision.Broadcast(Intent, Destination);
}

void USFVEnemyComponent::Evaluate(const AActor* Subject, float Delta)
{
    if (bViolation && Sees(Subject))
    {
        Memory = MemorySeconds;
        Decide(ESFVIntent::Intercept, Subject->GetActorLocation());
        return;
    }
    if (Intent == ESFVIntent::Duty) return;
    Memory -= FMath::Max(0.f, Delta);
    if (Memory <= 0.f) Decide(ESFVIntent::Duty, Home);
    else if (Intent == ESFVIntent::Intercept) Decide(ESFVIntent::Search, Destination);
}

void USFVEnemyComponent::TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Delta, TickType, TickFunction);
    const auto* PC = GetWorld()->GetFirstPlayerController();
    Evaluate(PC ? PC->GetPawn() : nullptr, Delta);
}
