#include "SFVChapterSet.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Production/Interaction/SFVControl.h"

#define LOCTEXT_NAMESPACE "SFVChapterSet"

FSFVChapterSet::FSFVChapterSet(UWorld* World, UStaticMesh* Shape, UMaterialInterface* Base)
    : Shell(World->SpawnActor<AActor>()), Root(NewObject<USceneComponent>(Shell)), Cube(Shape), Surface(Base)
{
    Shell->SetRootComponent(Root);
    Root->SetMobility(EComponentMobility::Static);
    Root->RegisterComponent();
}

void FSFVChapterSet::Finish(UStaticMeshComponent* Mesh, FVector Size, FLinearColor Color)
{
    Mesh->SetStaticMesh(Cube);
    Mesh->SetRelativeScale3D(Size / 100.);
    Mesh->SetCanEverAffectNavigation(false);
    Mesh->SetGenerateOverlapEvents(false);
    Mesh->SetCastShadow(false);
    auto*& Material = Materials.FindOrAdd(Color);
    if (!Material)
    {
        Material = UMaterialInstanceDynamic::Create(Surface, Shell);
        Material->SetVectorParameterValue(TEXT("Color"), Color);
    }
    Mesh->SetMaterial(0, Material);
}

UStaticMeshComponent* FSFVChapterSet::Box(FVector At, FVector Size, FLinearColor Color, bool bSolid, USceneComponent* Parent)
{
    auto* Part = NewObject<UStaticMeshComponent>(Parent ? Parent->GetOwner() : Shell);
    Part->SetMobility(Parent ? EComponentMobility::Movable : EComponentMobility::Static);
    Part->SetupAttachment(Parent ? Parent : Root);
    Part->SetRelativeLocation(At);
    Part->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    Finish(Part, Size, Color);
    Part->RegisterComponent();
    return Part;
}

UPointLightComponent* FSFVChapterSet::Lamp(FVector At, FLinearColor Color, float Intensity, float Radius)
{
    auto* Light = NewObject<UPointLightComponent>(Shell);
    Light->SetupAttachment(Root);
    Light->SetMobility(EComponentMobility::Movable);
    Light->SetRelativeLocation(At);
    Light->SetLightColor(Color);
    Light->SetIntensity(Intensity);
    Light->SetAttenuationRadius(Radius);
    Light->SetCastShadows(false);
    Light->RegisterComponent();
    return Light;
}

void FSFVChapterSet::Sign(const FText& Text, FVector At, double Yaw, float Height)
{
    auto* Label = NewObject<UTextRenderComponent>(Shell);
    Label->SetupAttachment(Root);
    Label->SetMobility(EComponentMobility::Static);
    Label->SetRelativeLocationAndRotation(At, FRotator(0,Yaw,0));
    Label->SetHorizontalAlignment(EHTA_Center);
    Label->SetVerticalAlignment(EVRTA_TextCenter);
    Label->SetText(Text);
    Label->SetWorldSize(Height);
    Label->SetCastShadow(false);
    Label->RegisterComponent();
}

void FSFVChapterSet::Portal(double X, double YMin, double YMax)
{
    Box({X,(YMin-60)/2,160}, {20,-60-YMin,320}, Plaster, true);
    Box({X,(YMax+60)/2,160}, {20,YMax-60,320}, Plaster, true);
    Box({X,0,270}, {20,120,100}, Plaster, true);
    Box({X,0,231}, {26,146,22}, Ink);
    Box({X,0,1}, {20,120,1}, Steel);
    for (double Side : {-1.,1.})
    {
        Box({X,66*Side,110}, {26,12,220}, Paint);
        Box({X,77*Side,108}, {22,3,216}, Steel);
        Box({X,67*Side,106}, {27,8,7}, Ochre);
    }
}

void FSFVChapterSet::Arrival()
{
    // Arrival / Descent axes. Keep all collision separate from trim and floor markings.
    Box({600,0,-10}, {1600,600,20}, Steel, true);
    Box({600,0,330}, {1600,600,20}, Plaster, true);
    Box({-200,0,160}, {20,600,320}, Paint, true);
    for (double Side : {-1.,1.})
    {
        Box({600,300*Side,160}, {1600,20,320}, Plaster, true);
        Box({600,289*Side,60}, {1590,2,120}, Paint);
        Box({600,288*Side,124}, {1590,2,3}, Ink);
        Box({600,287*Side,8}, {1590,5,16}, Steel);
        Box({0,280*Side,98}, {355,6,6}, Steel);
        Box({448,48*Side,.2}, {855,4,.4}, Ochre);
        for (double X : {-120., -20., 80., 290., 690., 900., 1300.})
            Box({X,287*Side,160}, {4,4,320}, Steel);
    }
    for (int32 X = -100; X < 1400; X += 100)
        Box({double(X),0,.05}, {1,575,.1}, Ink);
    for (int32 Y = -200; Y <= 200; Y += 100)
        Box({600,double(Y),.1}, {1580,1,.1}, Ink);

    Portal(195,-290,290);
    Portal(800,-290,290);
    Box({777,135,67}, {27,150,51}, Paint, true);
    Box({777,-90,67}, {27,60,51}, Paint, true);
    Box({179,108,124}, {16,49,102}, Ink, true);
    Box({169,108,124}, {5,41,95}, Steel);
    Box({168,108,154}, {8,36,19}, Ink);
    Sign(LOCTEXT("Cab", "01"), {163,108,154}, 180, 15);
    Box({777,102,127}, {22,45,79}, Ink, true);
    Box({773,-112,128}, {16,50,73}, Paint, true);
    for (int32 I = 0; I < 6; ++I)
        Box({764,-112,142.-I*4.}, {3,31,2}, Ink);
    Sign(LOCTEXT("Reception", "02"), {181,0,231}, 180, 18);
    Sign(LOCTEXT("Post", "03"), {786,0,231}, 180, 18);
    Box({510,237,42}, {236,92,84}, Paint, true);
    Box({510,236,88}, {244,99,8}, Paper, true);
    Box({485,236,97}, {52,36,10}, Ink);
    Box({536,248,93}, {31,21,2}, Paper);
    Box({560,-287,157}, {108,3,65}, Ink);
    Sign(LOCTEXT("Order", "214"), {560,-284,157}, 90, 50);

    // Checkpoint counter and charging cradle are on the accessible side of the post.
    Box({1100,-260,50}, {448,60,100}, Paint, true);
    Box({1100,-252,102}, {455,76,6}, Steel, true);
    Box({1100,-284,172}, {454,8,132}, Ink, true);
    for (double X : {885.,1080.,1315.})
        Box({X,-270,172}, {8,19,135}, Paint, true);
    Box({995,-255,137}, {84,40,64}, Steel, true);
    Box({995,-232,137}, {74,6,59}, Ink);
    Sign(LOCTEXT("Decoder", "D-17"), {995,-276,198}, 90, 26);

    for (double X : {0.,480.,1100.})
    {
        Box({X,0,312}, {40,200,16}, Ink);
        Box({X,0,303}, {28,185,3}, Paper);
        Lamp({X,0,268}, X == 0 ? FLinearColor(.71f,.88f,1.f) : FLinearColor(1.f,.82f,.57f), 2500);
    }
    Lamp({1010,-133,190}, {.66f,.88f,1.f}, 620, 280);
}

void FSFVChapterSet::Button(ASFVControl& Control, FVector At, bool bDevice)
{
    Control.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Control.Body->SetRelativeLocation(At);
    Control.Point->SetRelativeLocation(At);
    Finish(Control.Body, bDevice ? FVector(10,24,39) : FVector(8,24,16), Ochre);
    Control.ActiveOffset = bDevice ? FVector(-25,0,-19) : FVector(-4,0,0);
    if (bDevice)
    {
        // Attach details to a scaled body in normalised cube coordinates.
        Box({53,0,16}, {7,83,42}, Ink, false, Control.Body);
        Box({54,0,-26}, {8,60,9}, Steel, false, Control.Body);
    }
}

#undef LOCTEXT_NAMESPACE
