#include "SFVAnomalyComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

USFVAnomalyComponent::USFVAnomalyComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.bStartWithTickEnabled = false;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
    Probes.Add(FVector::ZeroVector);
}

void USFVAnomalyComponent::Arm()
{
    if (!bFired) SetComponentTickEnabled(true);
}

void USFVAnomalyComponent::ResetObservation(bool bAlreadyChanged)
{
    SetComponentTickEnabled(false);
    Absence = {};
    bFired = bAlreadyChanged;
}

bool USFVAnomalyComponent::HiddenFrom(APlayerController* Viewer) const
{
    if (!Viewer || !Viewer->GetPawn() || !Viewer->PlayerCameraManager || Probes.IsEmpty()) return false;
    FVector Eye;
    FRotator View;
    Viewer->GetPlayerViewPoint(Eye, View);
    if (FVector::DistSquared(Eye, GetComponentLocation()) < FMath::Square(SafeDistance)) return false;
    int32 Width, Height;
    Viewer->GetViewportSize(Width, Height);
    const bool bHasViewport = Width > 0 && Height > 0;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(SFVObservation), false, Viewer->GetPawn());
    Params.AddIgnoredActor(GetOwner());
    for (const FVector& Local : Probes)
    {
        const FVector Point = GetComponentTransform().TransformPosition(Local);
        if (View.Vector().Dot(Point - Eye) <= 0.) continue;
        FVector2D Pixel;
        if (bHasViewport && Viewer->ProjectWorldLocationToScreen(Point, Pixel, true)
            && (Pixel.X < -Width * FrameMargin || Pixel.X > Width * (1.f + FrameMargin)
             || Pixel.Y < -Height * FrameMargin || Pixel.Y > Height * (1.f + FrameMargin))) continue;
        if (!GetWorld()->LineTraceTestByChannel(Eye, Point, ECC_Visibility, Params)) return false;
    }
    return true;
}

void USFVAnomalyComponent::TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Delta, TickType, TickFunction);
    if (!bFired && Absence.Step(Delta, HiddenFrom(GetWorld()->GetFirstPlayerController()), Delay))
    {
        bFired = true;
        SetComponentTickEnabled(false);
        OnChange.Broadcast();
    }
}
