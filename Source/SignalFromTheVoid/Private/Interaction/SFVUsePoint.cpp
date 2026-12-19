#include "SFVUsePoint.h"

#include "SFVInteraction.h"

void USFVUsePoint::BeginPlay()
{
    Super::BeginPlay();
    GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Points.AddUnique(this);
}

void USFVUsePoint::EndPlay(const EEndPlayReason::Type Reason)
{
    if (auto* Registry = GetWorld()->GetSubsystem<USFVInteractionSubsystem>())
        Registry->Points.Remove(this);
    Super::EndPlay(Reason);
}

USFVUsePoint* USFVInteractionSubsystem::Resolve(APlayerController* User) const
{
    if (!IsValid(User) || User->GetWorld() != GetWorld() || !User->GetPawn()) return nullptr;
    FVector Eye;
    FRotator Rotation;
    User->GetPlayerViewPoint(Eye, Rotation);
    const FVector Forward = Rotation.Vector();
    USFVUsePoint* Best = nullptr;
    double BestDot = -1.;
    double BestDist = MAX_dbl;
    for (const auto& Entry : Points)
    {
        USFVUsePoint* Point = Entry.Get();
        if (!Point || !Point->bEnabled || !Point->IsRegistered()) continue;
        const FVector Delta = Point->GetComponentLocation() - Eye;
        const double Dist = Delta.SizeSquared();
        if (Dist > FMath::Square(Point->Reach) || Dist < UE_SMALL_NUMBER) continue;
        const double Dot = Forward.Dot(Delta.GetSafeNormal());
        if (Dot < BestDot || (Dot == BestDot && Dist >= BestDist)) continue;
        const FSFVInteraction Query{Point->Reach, Point->MinCosine};
        const FVector Face = Point->bTwoSided ? FVector::ZeroVector : Point->GetForwardVector();
        if (Query.CanUse(*User, Point->GetComponentLocation(), Face, Point->GetOwner()))
        {
            Best = Point;
            BestDot = Dot;
            BestDist = Dist;
        }
    }
    return Best;
}

bool USFVInteractionSubsystem::Use(APlayerController* User)
{
    // Revalidate at the actual press. Listeners can disable or destroy the point.
    USFVUsePoint* Point = Resolve(User);
    if (!Point) return false;
    Point->OnUsed.Broadcast(Point, User);
    return true;
}
