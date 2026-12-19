#include "SFVRelayPanel.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

ASFVRelayPanel::ASFVRelayPanel()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Mount")));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Iron(TEXT("/Game/SFV/Art/Relay/MI_Relay_Iron"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Rubber(TEXT("/Game/SFV/Art/Relay/MI_Relay_Rubber"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Orange(TEXT("/Game/SFV/Art/Relay/MI_Relay_Orange"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Screen(TEXT("/Game/SFV/Art/Relay/MI_Relay_Screen"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Tape(TEXT("/Game/SFV/Art/Relay/MI_Relay_Strip"));

    const auto Part = [this](FName Name, FVector Center, FVector Size, UMaterialInterface* Material)
    {
        auto* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Name);
        Mesh->SetupAttachment(GetRootComponent());
        Mesh->SetStaticMesh(Cube.Object);
        Mesh->SetMaterial(0, Material);
        Mesh->SetRelativeLocation(Center);
        Mesh->SetRelativeScale3D(Size / 100.);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Mesh->SetGenerateOverlapEvents(false);
        Mesh->SetCanEverAffectNavigation(false);
        Mesh->SetCastShadow(false);
        return Mesh;
    };

    Part(TEXT("Bezel"), {0, 0, 0}, {2, 33, 30}, Iron.Object);
    Part(TEXT("Dial"), {-1, 0, 0}, {1, 30, 27}, Rubber.Object);
    Part(TEXT("Rail"), {-1.6, -7, 0}, {.6, 3, 23}, Iron.Object);
    Slider = Part(TEXT("Slider"), {-3, -7, 7}, {3, 6, 6}, Orange.Object);
    FrameSeal = Part(TEXT("Witness"), {-2, -13, 7}, {1, 5, 1.8}, Tape.Object);
    SliderSeal = Part(TEXT("Seal"), {-4.6, -7, 7}, {.6, 6, 1.8}, Tape.Object);
    FrameSeal->SetVisibility(false);
    SliderSeal->SetVisibility(false);

    // Code key physically engraved beside each detent, readable without colour or sound.
    Part(TEXT("Top1"), {-1.6, 0, 7}, {.6, 2, 2}, Screen.Object);
    Part(TEXT("Top2"), {-1.6, 4, 7}, {.6, 2, 2}, Screen.Object);
    Part(TEXT("Top3"), {-1.6, 10, 7}, {.6, 6, 2}, Screen.Object);
    Part(TEXT("Bottom1"), {-1.6, 2, -7}, {.6, 6, 2}, Screen.Object);
    Part(TEXT("Bottom2"), {-1.6, 8, -7}, {.6, 2, 2}, Screen.Object);
    Part(TEXT("Bottom3"), {-1.6, 12, -7}, {.6, 2, 2}, Screen.Object);
}

void ASFVRelayPanel::Apply(const FSFVRelaySession& Session)
{
    const bool bSealed = Session.Seal() != ESFVRhythm::Silence;
    FrameSeal->SetVisibility(bSealed);
    SliderSeal->SetVisibility(bSealed);
    const double Z = Session.Lever() == ESFVRhythm::ShortShortLong ? 7. : -7.;
    Slider->SetRelativeLocation({-3, -7, Z});
    SliderSeal->SetRelativeLocation({-4.6, -7, Z});
}
