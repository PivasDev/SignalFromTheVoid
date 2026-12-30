#include "SFVChapterSet.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Production/Interaction/SFVControl.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Power/SFVPowerPanel.h"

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

void FSFVChapterSet::Portal(double X, double YMin, double YMax, double Y)
{
    Box({X,(YMin+Y-60)/2,160}, {20,Y-60-YMin,320}, Plaster, true);
    Box({X,(YMax+Y+60)/2,160}, {20,YMax-Y-60,320}, Plaster, true);
    Box({X,Y,270}, {20,120,100}, Plaster, true);
    Box({X,Y,231}, {26,146,22}, Ink);
    Box({X,Y,.35}, {20,120,.7}, Steel);
    for (double Side : {-1.,1.})
    {
        Box({X,Y+66*Side,110}, {26,12,220}, Paint);
        Box({X,Y+77*Side,108}, {22,3,216}, Steel);
        Box({X,Y+67*Side,106}, {27,8,7}, Ochre);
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
        const double End = Side < 0 ? 600. : 1400.;
        const double Center = (End - 200.) / 2.;
        Box({Center,300*Side,160}, {End+200,20,320}, Plaster, true);
        Box({Center,289*Side,60}, {End+190,2,120}, Paint);
        Box({Center,288*Side,124}, {End+190,2,3}, Ink);
        Box({Center,287*Side,8}, {End+190,5,16}, Steel);
        Box({0,280*Side,98}, {355,6,6}, Steel);
        Box({448,48*Side,.2}, {855,4,.4}, Ochre);
        for (double X : {-120., -20., 80., 290., 690., 900., 1300.})
            if (X < End) Box({X,287*Side,160}, {4,4,320}, Steel);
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
    Box({164,108,131}, {9,29,21}, Ink);
    Box({168,108,154}, {8,36,19}, Ink);
    Sign(LOCTEXT("Cab", "01"), {163,108,154}, 180, 15);
    Box({777,102,127}, {22,45,79}, Ink, true);
    Box({778,-112,128}, {16,50,73}, Paint, true);
    for (int32 I = 0; I < 6; ++I)
        Box({769,-112,158.-I*4.}, {3,31,2}, Ink);
    Box({778,169,121}, {22,60,78}, Paint, true);
    Box({765,169,125}, {6,47,19}, Ink);
    Sign(LOCTEXT("Pass","214"), {765,169,147}, 180, 15);
    Sign(LOCTEXT("Reception", "02"), {181,0,231}, 180, 18);
    Sign(LOCTEXT("Post", "03"), {786,0,231}, 180, 18);
    Box({510,237,42}, {236,92,84}, Paint, true);
    Box({510,236,88}, {244,99,8}, Paper, true);
    Box({485,236,97}, {52,36,10}, Ink);
    Box({536,248,93}, {31,21,2}, Paper);
    Box({560,-287,157}, {108,3,65}, Ink);
    Sign(LOCTEXT("Order", "214"), {560,-284,157}, 90, 50);

    // Checkpoint counter and charging cradle are on the accessible side of the post.
    CrossWall(-300,600,1400,1300,LOCTEXT("PostNumber", "04"));
    Box({1050,-260,50}, {348,60,100}, Paint, true);
    Box({1050,-252,102}, {354,76,6}, Steel, true);
    Box({1050,-284,172}, {354,8,132}, Ink, true);
    for (double X : {885.,1068.,1218.})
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
    Lamp({1010,-133,190}, {.66f,.88f,1.f}, 150, 280);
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

void FSFVChapterSet::CrossWall(double Y, double Start, double End, double Opening, const FText& Number)
{
    Box({(Start+Opening-60)/2,Y,160}, {Opening-60-Start,20,320}, Plaster, true);
    Box({(End+Opening+60)/2,Y,160}, {End-Opening-60,20,320}, Plaster, true);
    Box({Opening,Y,270}, {120,20,100}, Plaster, true);
    Box({Opening,Y,235}, {144,28,30}, Ink);
    for (double Side : {-1.,1.})
    {
        Box({Opening+66*Side,Y,110}, {12,26,220}, Paint);
        Box({Opening+66*Side,Y,115}, {12,27,9}, Ochre);
        Sign(Number, {Opening,Y+15*Side,235}, 90*Side, 22);
    }
}

void FSFVChapterSet::Pass(ASFVControl& Control)
{
    auto* Card = Control.Body.Get();
    Finish(Card, {3,32,14}, Paper);
    // Square of missing enamel at the top right, visible before the reader releases the card.
    Box({0,-6,61}, {100,88,22}, Paper, false, Card);
    Box({52,-28,10}, {8,23,61}, Paint, false, Card);
    Box({52,14,29}, {8,40,12}, Ink, false, Card);
    Box({52,8,8}, {8,29,7}, Steel, false, Card);
    Box({52,0,-36}, {8,100,11}, Ochre, false, Card);
}

void FSFVChapterSet::LineSelector(USFVUsePoint& Selector, TObjectPtr<UStaticMeshComponent>& Desk,
    TObjectPtr<UStaticMeshComponent>& Speaker)
{
    // Numbers sit on the plate. The lit mark next to one shows the chosen line without sound.
    const FVector At = Selector.GetComponentLocation();
    Box(At + FVector(0,9,0), {92,8,28}, Ink);
    Box({0,0,0}, {8,14,14}, Ochre, false, &Selector);
    Sign(LOCTEXT("Desk","10"), At + FVector(-32,4,0), -90, 13);
    Sign(LOCTEXT("Speaker","17"), At + FVector(32,4,0), -90, 13);
    Desk = Box({3,-32,-10}, {3,18,4}, Paper, false, &Selector);
    Speaker = Box({3,32,-10}, {3,18,4}, Paper, false, &Selector);
}

void FSFVChapterSet::Door(ASFVDoor& Gate)
{
    // The hinge sits beyond the jamb. Leave the 120 cm opening clear when the leaf is parked.
    Gate.Front->SetRelativeLocation({34,148,121});
    Gate.Rear->SetRelativeLocation({-5,148,121});
    Box({0,0,0}, {6,110,210}, Paint, false, Gate.Leaf);
    for (double Side : {-1.,1.})
    {
        Box({3.5*Side,0,30}, {1,88,64}, Steel, false, Gate.Leaf);
        for (int32 I=0; I<5; ++I)
            Box({4.5*Side,0,50.-9*I}, {1,71,3}, Ink, false, Gate.Leaf);
        Box({3.5*Side,0,-59}, {1,109,7}, Ochre, false, Gate.Leaf);
    }
    for (auto* Point : {Gate.Front.Get(),Gate.Rear.Get()})
    {
        Box({-6,0,0}, {12,35,51}, Ink, false, Point);
        Box({0,0,0}, {8,23,26}, Ochre, false, Point);
    }
}

void FSFVChapterSet::Feeder(ASFVPowerPanel& Panel, TArray<TObjectPtr<UStaticMeshComponent>>& Switches)
{
    Box({2040,570,120}, {48,182,214}, Paint, true);
    Box({2066,570,132}, {5,165,146}, Ink);
    Sign(LOCTEXT("Panel", "10 A"), {2070,570,182}, 0, 26);
    for (auto* Point : {Panel.Main.Get(), Panel.Comms.Get(), Panel.Light.Get(), Panel.ResetPoint.Get()})
    {
        Box({-6,0,0}, {5,28,62}, Steel, false, Point);
        Box({-3,0,0}, {2,7,48}, Ink, false, Point);
        Switches.Add(Box({0,0,0}, {12,22,10}, Point == Panel.ResetPoint ? Red : Ochre, false, Point));
    }
    const auto Mark = [this](const USFVUsePoint* Point, const FText& Label)
    {
        Sign(Label, Point->GetComponentLocation() + FVector(-8,0,-47), 0, 18);
    };
    Mark(Panel.Main, LOCTEXT("Main", "I"));
    Mark(Panel.Comms, LOCTEXT("Comms", "6"));
    Mark(Panel.Light, LOCTEXT("Light", "7"));
    Mark(Panel.ResetPoint, LOCTEXT("Reset", "R"));
}

void FSFVChapterSet::Service()
{
    // Post, plant room and communications follow the Descent axes. Return via the west wall.
    const auto Room = [this](double X, double Y, double Width, double Depth)
    {
        Box({X,Y,-10}, {Width,Depth,20}, Steel, true);
        Box({X,Y,330}, {Width,Depth,20}, Plaster, true);
        Box({X,Y,312}, {145,47,16}, Ink);
        Box({X,Y,302}, {131,36,4}, Paper);
    };
    Room(1000,-600,800,600);
    Box({600,-600,160}, {20,600,320}, Paint, true);
    Box({1000,-900,160}, {800,20,320}, Plaster, true);
    Portal(1400,-900,-300,-600);
    Lamp({1030,-570,270}, {.94f,.82f,.62f}, 3100);
    // A sealed return tray, distinct from the D-17 charging cradle.
    Box({1142,-260,139}, {114,40,67}, Steel, true);
    Box({1142,-237,139}, {103,6,56}, Ink);
    Sign(LOCTEXT("Tray", "214"), {1142,-275,198}, 90, 27);
    // The fake camera feed has a permanently dark lamp. The adjacent lamp has its own circuit.
    Box({1050,-835,58}, {360,102,116}, Paint, true);
    Box({1050,-829,116}, {365,116,7}, Steel, true);
    Box({967,-826,164}, {143,44,86}, Ink, true);
    Box({967,-802,164}, {132,5,74}, Paint);
    Box({967,-798,177}, {67,3,14}, Ink);
    Box({967,-798,151}, {46,3,25}, Steel);
    Box({967,-796,149}, {35,2,20}, Ink);
    Sign(LOCTEXT("Feed", "LIVE"), {1012,-796,191}, 90, 12);
    Box({1110,-824,149}, {68,67,61}, Ink, true);
    Box({1136,-858,207}, {146,27,32}, Paint, true);
    Box({1136,-842,207}, {131,6,18}, Steel);
    Sign(LOCTEXT("LampID", "04"), {1110,-788,169}, 90, 13);

    Portal(1400,-290,290);
    Sign(LOCTEXT("Service", "05"), {1386,0,231}, 180, 18);
    Room(2300,100,1800,400);
    Box({1700,-100,160}, {600,20,320}, Plaster, true);
    Box({1500,300,160}, {200,20,320}, Paint, true);
    CrossWall(300,1600,2600,2300,LOCTEXT("Power","06"));
    Box({2900,300,160}, {600,20,320}, Paint, true);
    CrossWall(-100,2000,3000,2700,LOCTEXT("Comms","07"));
    Box({3100,-100,160}, {200,20,320}, Paint, true);
    Portal(3200,-90,290);
    for (double X : {1650.,2110.,2600.,3030.})
    {
        Lamp({X,100,254}, {.81f,.91f,1.f}, 1700, 420);
        Box({X,100,305}, {26,369,29}, Paint);
        for (double Y : {-80.,278.}) Box({X,Y,142}, {26,20,291}, Steel);
    }
    Box({2310,14,.2}, {1720,6,.4}, Ochre);
    Box({2300,281,.2}, {6,530,.4}, Ochre);
    Box({2700,-240,.2}, {6,502,.4}, Paper);
    Box({1800,-62,148}, {130,56,110}, Ink, true);
    for (int32 I=0; I<7; ++I) Box({1800,-31,192.-6*I}, {114,6,3}, Steel);
    Sign(LOCTEXT("Source", "17"), {1800,-33,225}, 90, 27);

    Room(2100,600,1000,600);
    for (double X : {1600.,2600.}) Box({X,600,160}, {20,600,320}, Steel, true);
    Box({2100,900,160}, {1000,20,320}, Paint, true);
    Lamp({2240,610,259}, {1.f,.72f,.45f}, 2200);
    for (double X : {1740.,1810.,1880.}) Box({X,812,119}, {64,130,238}, Ink, true);

    Room(2500,-500,1000,800);
    Portal(2000,-900,-100,-600);
    Box({3000,-500,160}, {20,800,320}, Steel, true);
    Box({2500,-900,160}, {1000,20,320}, Plaster, true);
    Lamp({2430,-530,277}, {.78f,.86f,1.f}, 2800);
    Box({2300,-830,112}, {176,110,224}, Paint, true);
    Box({2300,-769,150}, {144,13,116}, Ink);
    Sign(LOCTEXT("Line", "214"), {2300,-761,180}, 90, 27);
    for (int32 I=0; I<5; ++I) Box({2300,-760,104.-6*I}, {105,6,3}, Steel);
}

void FSFVChapterSet::Housing()
{
    // Short, walkable return from communications to the same post (B08).
    Box({1700,-600,-10}, {600,300,20}, Steel, true);
    Box({1700,-600,330}, {600,300,20}, Plaster, true);
    for (double Side : {-1.,1.})
    {
        Box({1700,-600+150*Side,160}, {600,20,320}, Paint, true);
        Box({1700,-600+139*Side,119}, {600,3,7}, Ochre);
        Box({1700,-600+36*Side,.15}, {600,4,.3}, Paper);
    }
    Box({2020,-702,128}, {19,48,75}, Ink, true);
    Sign(LOCTEXT("Return","08"), {2014,-600,231}, 0, 18);
    Sign(LOCTEXT("ReturnPost","04"), {1414,-600,231}, 0, 18);
    Lamp({1700,-600,240}, {1.f,.72f,.42f}, 1440, 410);

    // Choice on the approach to the bypass. Both actions use the same manual gate.
    Box({2940,273,120}, {239,32,220}, Ink, true);
    Box({2880,254,143}, {102,8,136}, Paint);
    Box({3000,254,143}, {102,8,136}, Steel);
    Sign(LOCTEXT("Proof","A   214"), {2880,248,184}, -90, 20);
    Sign(LOCTEXT("Call","B   LINE"), {3000,248,184}, -90, 20);
    for (double X : {2880.,3000.})
        Box({X,248,132}, {48,8,43}, Ink);
    Sign(LOCTEXT("Gate","10"), {3186,0,231}, 180, 18);
    Box({3400,100,-10}, {400,400,20}, Ink, true);
    Box({3400,100,330}, {400,400,20}, Steel, true);
    for (double Y : {-100.,300.}) Box({3400,Y,160}, {400,20,320}, Steel, true);
    for (double X : {3290.,3500.})
    {
        Box({X,100,300}, {20,380,34}, Ink);
        for (double Y : {-86.,286.})
            Box({X,Y,146}, {20,8,292}, Ink);
    }
    Lamp({3430,95,241}, {1.f,.54f,.24f}, 1200, 365);
    Portal(3600,-300,290);
    Sign(LOCTEXT("House","214"), {3586,0,231}, 180, 17);
    // A small domestic room rather than an exit in the doorway.
    Box({3920,0,-10}, {640,600,20}, Paint, true);
    Box({3920,0,330}, {640,600,20}, Paper, true);
    Box({4240,0,160}, {20,600,320}, Plaster, true);
    for (double Y : {-300.,300.}) Box({3920,Y,160}, {640,20,320}, Plaster, true);
    Box({3900,-210,25}, {236,122,50}, Ink, true);
    Box({3900,-210,54}, {226,117,18}, Paper, true);
    Box({3982,-210,71}, {45,80,16}, Plaster);
    Box({3870,-210,67}, {167,118,8}, Steel);
    Box({3890,223,40}, {177,87,80}, Paint, true);
    Box({3890,223,84}, {185,95,8}, Paper, true);
    Box({3890,223,92}, {51,64,9}, Steel);
    Box({3890,223,98}, {48,59,5}, Paint);
    Box({3900,0,299}, {92,92,39}, Steel);
    Box({3900,0,278}, {84,84,5}, Paper);
    Box({4219,0,161}, {19,183,181}, Paint, true);
    Box({4205,0,133}, {10,71,57}, Ink);
    Sign(LOCTEXT("Order","214"), {4208,0,205}, 180, 63);
    Lamp({3910,0,254}, {1.f,.76f,.47f}, 2750, 620);
}

#undef LOCTEXT_NAMESPACE
