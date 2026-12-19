#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

struct FSFVInteraction
{
    double Reach = 185.;
    double MinCosine = .90;
    ECollisionChannel Channel = ECC_Visibility;

    bool InCone(FVector Eye, FVector Forward, FVector Point, FVector FaceNormal) const
    {
        const FVector Delta = Point - Eye;
        return Reach > 0 && Delta.SizeSquared() <= Reach * Reach
            && (FaceNormal.IsNearlyZero() || Delta.Dot(FaceNormal) < 0.)
            && Forward.GetSafeNormal().Dot(Delta.GetSafeNormal()) >= MinCosine;
    }

    bool CanUse(const APlayerController& PC, FVector Point, FVector FaceNormal = FVector::ZeroVector,
        const AActor* Target = nullptr) const
    {
        if (!PC.GetPawn()) return false;
        FVector Eye;
        FRotator Rotation;
        PC.GetPlayerViewPoint(Eye, Rotation);
        if (!InCone(Eye, Rotation.Vector(), Point, FaceNormal)) return false;
        FHitResult Hit;
        return !PC.GetWorld()->LineTraceSingleByChannel(Hit, Eye, Point, Channel,
            FCollisionQueryParams(SCENE_QUERY_STAT(SFVInteraction), false, PC.GetPawn()))
            || (Target && Hit.GetActor() == Target);
    }
};
