#include "SFVLabMode.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Interaction/SFVControl.h"
#include "Production/Power/SFVPowerPanel.h"
#include "Production/Save/SFVRunSave.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "SFVLab"

namespace SFVLab
{
    const FName PanelId(TEXT("Lab.Feeder"));
    const FName DoorId(TEXT("Lab.Gate"));
}

void ASFVLabMode::UpgradeCheckpoint(USFVRunSave& Save) const
{
    if (Save.Parts.Num() == 2 && Save.Parts.Contains(TEXT("Lab.Release")) && Save.Parts.Contains(TEXT("Lab.Route")))
    {
        Save.Parts.Add(SFVLab::PanelId, GetDefault<USFVPowerPanelState>()->State);
        Save.Parts.Add(SFVLab::DoorId, GetDefault<USFVDoorState>()->State);
    }
}

ASFVLabMode::ASFVLabMode()
{
    ChapterId = TEXT("Lab");
    HUDClass = ASFVLabHUD::StaticClass();
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Shape(TEXT("/Engine/BasicShapes/Cube"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> PaintBase(TEXT("/Engine/BasicShapes/BasicShapeMaterial"));
    Cube = Shape.Object;
    Surface = PaintBase.Object;
}

AActor* ASFVLabMode::ChoosePlayerStart_Implementation(AController* Player)
{
    return Entrance ? Entrance.Get() : Super::ChoosePlayerStart_Implementation(Player);
}

void ASFVLabMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
    Super::InitGame(MapName, Options, ErrorMessage);
    UWorld* World = GetWorld();
    GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->Restore({});
    Entrance = World->SpawnActor<APlayerStart>(FVector(0, 0, 92), FRotator::ZeroRotator);
    if (!Cube || !Surface || !Entrance)
    {
        ErrorMessage = TEXT("SFV lab missing its start or engine primitive");
        return;
    }

    // Everything below belongs to this disposable fixture, never to a campaign map.
    auto* Shell = World->SpawnActor<AActor>();
    auto* Root = NewObject<USceneComponent>(Shell);
    Shell->SetRootComponent(Root);
    Root->SetMobility(EComponentMobility::Static);
    Root->RegisterComponent();
    const FLinearColor Wall(.45f,.52f,.48f), Enamel(.06f,.19f,.17f), Metal(.055f,.072f,.085f);
    const FLinearColor Trim(.24f,.31f,.30f), Brass(.87f,.42f,.095f), White(.87f,.89f,.76f);
    TMap<FLinearColor, UMaterialInstanceDynamic*> Palette;
    const auto Paint = [this, Shell, &Palette](UStaticMeshComponent* Part, FVector Size, FLinearColor Color)
    {
        Part->SetStaticMesh(Cube);
        Part->SetRelativeScale3D(Size / 100.);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(false);
        auto*& Material = Palette.FindOrAdd(Color);
        if (!Material)
        {
            Material = UMaterialInstanceDynamic::Create(Surface, Shell);
            Material->SetVectorParameterValue(TEXT("Color"), Color);
        }
        Part->SetMaterial(0, Material);
    };
    const auto Box = [Shell, Root, Paint](FVector At, FVector Size, FLinearColor Color, bool bSolid = false)
    {
        auto* Part = NewObject<UStaticMeshComponent>(Shell);
        Part->SetMobility(EComponentMobility::Static);
        Part->SetupAttachment(Root);
        Part->SetRelativeLocation(At);
        Part->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
        Paint(Part, Size, Color);
        Part->RegisterComponent();
    };
    Box({100,0,-10}, {1120,740,20}, Trim, true);
    Box({100,0,330}, {1120,740,20}, Wall, true);
    for (int Sign : {-1,1})
    {
        Box({100,370.*Sign,160}, {1120,20,320}, Wall, true);
        Box({100,359.*Sign,68}, {1120,2,136}, Enamel);
        Box({100,358.*Sign,142}, {1120,3,3}, Brass);
        Box({100+560.*Sign,0,160}, {20,740,320}, Wall, true);
        Box({100+549.*Sign,0,68}, {2,720,136}, Enamel);
        Box({100+548.*Sign,0,142}, {3,720,3}, Brass);
        Box({-120,218.*Sign,.15}, {600,5,.3}, White);
    }
    for (int X = -400; X <= 600; X += 100)
    {
        Box({double(X),0,.1}, {1,720,.2}, Metal);
        if (X % 200 == 0) Box({double(X),0,310}, {14,720,20}, Trim);
    }
    for (int Y = -300; Y <= 300; Y += 100)
        Box({100,double(Y),.075}, {1100,1,.15}, Metal);

    const auto Lamp = [Shell, Root](FVector At, FLinearColor Color, float Intensity)
    {
        auto* Light = NewObject<UPointLightComponent>(Shell);
        Light->SetupAttachment(Root);
        Light->SetMobility(EComponentMobility::Movable);
        Light->SetRelativeLocation(At);
        Light->SetLightColor(Color);
        Light->SetIntensity(Intensity);
        Light->SetAttenuationRadius(680.f);
        Light->SetCastShadows(false);
        Light->RegisterComponent();
        return Light;
    };
    Lamp({-120,25,270}, {.72f,.88f,1.f}, 2400.f);
    Lamp({280,-120,255}, {1.f,.74f,.46f}, 1150.f);
    Lamp({70,80,220}, {1.f,.90f,.76f}, 250.f);

    // Two separate cabinets. Mark the first with one stripe, the second with two.
    for (int Index = 0; Index < 2; ++Index)
    {
        const double Y = Index * 110.;
        Box({173,Y,96}, {44,88,192}, Enamel, true);
        Box({173,Y,6}, {50,91,12}, Metal);
        Box({173,Y,194}, {48,92,4}, Trim);
        Box({150,Y,145}, {3,76,76}, Trim);
        Box({148,Y,145}, {2,67,68}, Metal);
        Box({146,Y,145}, {2,8,50}, Trim);
        Box({144,Y,145}, {2,4,46}, Metal);
        Box({146,Y+22,165}, {2,6,2}, Brass);
        Box({146,Y+22,125}, {2,6,2}, White);
        for (int N = 0; N <= Index; ++N) Box({148,Y-30+N*7,188}, {4,4,6}, White);
        for (int N = 0; N < 5; ++N) Box({150,Y,32.+N*6}, {3,52,2}, Metal);
        for (int N = -2; N <= 2; ++N) Box({146,Y-19,145.+N*10}, {2,8,1}, White);

        auto* Control = World->SpawnActor<ASFVControl>(FVector(140,Y,145), FRotator(0,180,0));
        if (!Control)
        {
            ErrorMessage = TEXT("SFV lab control spawn failed");
            return;
        }
        const FName Id = Index == 0 ? TEXT("Lab.Release") : TEXT("Lab.Route");
        Control->State->PersistentId = Id;
        Control->Event.Id = Id;
        Control->Point->SetRelativeLocation({5,0,0});
        Control->Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Control->Body->SetRelativeLocation({0,0,-19});
        Paint(Control->Body, {13,26,9}, Index == 0 ? Brass : White);
        Control->ActiveOffset = {0,0,38};
        if (Index == 0)
        {
            Control->bOneShot = true;
            Control->Point->Prompt = LOCTEXT("Release", "Снять блокировку");
        }
        else
        {
            Control->HoldSeconds = .65f;
            Control->Event.RequiresAll.Add(TEXT("Lab.Release"));
            Control->LockedPrompt = LOCTEXT("Locked", "Сначала снимите блокировку на левом щите");
            Control->Point->Prompt = LOCTEXT("Route", "Поднять рычаг");
            Control->ReversePrompt = LOCTEXT("Return", "Опустить рычаг");
        }
    }

    Panel = World->SpawnActor<ASFVPowerPanel>(FVector(130,-330,130), FRotator(0,90,0));
    Door = World->SpawnActor<ASFVDoor>(FVector(390,-100,0), FRotator(0,180,0));
    if (!Panel || !Door)
    {
        ErrorMessage = TEXT("SFV lab equipment spawn failed");
        return;
    }
    Panel->State->PersistentId = SFVLab::PanelId;
    Door->State->PersistentId = SFVLab::DoorId;

    // The fixture supplies removable visuals. Collision belongs to the mechanism.
    const auto Detail = [Paint](USceneComponent* Parent, FVector At, FVector Size, FLinearColor Color)
    {
        auto* Part = NewObject<UStaticMeshComponent>(Parent->GetOwner());
        Part->SetupAttachment(Parent);
        Part->SetRelativeLocation(At);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Paint(Part, Size, Color);
        Part->RegisterComponent();
        return Part;
    };
    const FLinearColor Red(.85f,.072f,.026f), Green(.09f,.83f,.39f);
    Box({130,-350,115}, {166,20,192}, Enamel, true);
    Box({130,-339,135}, {156,2,106}, Metal);
    Box({130,-337,183}, {154,2,4}, Brass);
    Box({130,-337,90}, {154,2,2}, Trim);
    int32 Index = 0;
    for (auto* Point : {Panel->Main.Get(), Panel->Comms.Get(), Panel->Light.Get(), Panel->ResetPoint.Get()})
    {
        const bool bFuse = Point == Panel->ResetPoint;
        Detail(Point, {-7,0,0}, {3,29,50}, Trim);
        Detail(Point, {-5,0,0}, {2,22,42}, Metal);
        Detail(Point, {-3,0,0}, {3,5,32}, Enamel);
        Detail(Point, {-6,0,32}, {5,19,7}, Metal);
        Switches.Add(Detail(Point, {0,0,0}, {10,19,9}, bFuse ? Red : Index == 0 ? Brass : White));
        Indicators.Add(Detail(Point, {-3,0,32}, {3,15,4}, bFuse ? Red : Green));
        ++Index;
    }
    // The partition seals the room. Each jamb leaves clearance for the rotating leaf.
    Box({390,132.5,160}, {12,455,320}, Wall, true);
    Box({390,-286,160}, {12,148,320}, Wall, true);
    Box({390,-153.5,267}, {12,117,106}, Wall, true);
    for (const double Y : {-219., -88.}) Box({390,Y,107}, {16,14,214}, Enamel);
    Box({390,-153.5,218}, {16,145,8}, Enamel);
    Detail(Door->Leaf, {0,0,0}, {6,110,210}, Enamel);
    for (const int32 Side : {-1,1})
    {
        Detail(Door->Leaf, {3.1*Side,0,24}, {.6,92,120}, Metal);
        for (int32 Slat = 0; Slat < 4; ++Slat)
            Detail(Door->Leaf, {3.6*Side,0,52.-Slat*7.}, {.7,67,2}, Trim);
        Detail(Door->Leaf, {3.5*Side,0,-56}, {1,108,8}, Brass);
    }
    for (auto* Point : {Door->Front.Get(), Door->Rear.Get()})
    {
        Detail(Point, {-1,0,0}, {4,14,38}, Metal);
        Detail(Point, {1,0,0}, {5,11,17}, Point == Door->Rear ? Brass : White);
    }
    Indicators.Add(Detail(Door->Front, {2,0,14}, {3,10,4}, Green));
    Detail(Door->Rear, {2,0,14}, {3,10,4}, Brass);
    // The exit marker and interior release remain usable on the independent emergency supply.
    Box({390,-155,235}, {16,74,6}, Brass);
    Lamp({550,-158,195}, {1.f,.47f,.15f}, 290.f);
    CommsLamp = Lamp({147,-290,173}, {.14f,.69f,1.f}, 380.f);
    RouteLamp = Lamp({404,-158,240}, {.75f,1.f,.85f}, 2600.f);
    Door->ConnectLightCircuit(Panel);
    Panel->OnPowerChanged.AddDynamic(this, &ThisClass::RefreshPower);
    RefreshPower(true);
}

void ASFVLabMode::RefreshPower(bool bRestoring)
{
    const bool bLive = Panel->HasLightPower();
    RouteLamp->SetVisibility(bLive);
    CommsLamp->SetVisibility(Panel->HasCommsPower());
    const bool Positions[] = {Panel->IsMainOn(), Panel->IsCommsOn(), Panel->IsLightOn(), Panel->IsTripped()};
    const bool Outputs[] = {Panel->IsMainOn() && !Panel->IsTripped(), Panel->HasCommsPower(),
        bLive, Panel->IsTripped(), bLive};
    for (int32 Index = 0; Index < Switches.Num(); ++Index)
        Switches[Index]->SetRelativeLocation(FVector(0,0,Positions[Index] ? 11 : -11));
    for (int32 Index = 0; Index < Indicators.Num(); ++Index)
        Indicators[Index]->SetVisibility(Outputs[Index]);
}

void ASFVLabHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || UGameplayStatics::IsGamePaused(this)) return;
    const auto* Lab = GetWorld()->GetAuthGameMode<ASFVLabMode>();
    if (!Lab || !IsValid(Lab->Panel) || !IsValid(Lab->Door) || !PlayerOwner->GetPawn()) return;
    const auto* Panel = Lab->Panel.Get();
    const auto* Door = Lab->Door.Get();
    const FVector Position = PlayerOwner->GetPawn()->GetActorLocation();
    const bool bInside = Door->GetActorTransform().InverseTransformPosition(Position).X < 0.;
    FText Task;
    if (Door->IsObstructed())
        Task = LOCTEXT("Blocked", "Освободите ход двери и снова нажмите E на кнопке");
    else if (bInside)
        Task = LOCTEXT("Inside", "Внутренняя ручка работает и без питания");
    else if (Panel->IsTripped())
        Task = LOCTEXT("Trip", "Отключите ввод и одну нагрузку, затем замените вставку");
    else if (Door->IsOpen())
        Task = LOCTEXT("Through", "Пройдите в проём и проверьте внутреннюю ручку");
    else if (Panel->HasLightPower())
        Task = LOCTEXT("Open", "Нажмите E на белой кнопке у двери");
    else if (Panel->HasCommsPower())
        Task = LOCTEXT("Switch", "Отключите связь перед включением света");
    else
        Task = LOCTEXT("Start", "Щит на левой стене   /   Включите ввод и свет для доступа к двери");
    const float S = FMath::Clamp(FMath::Min(Canvas->SizeX/1280.f, Canvas->SizeY/720.f), .65f, 2.5f);
    const FLinearColor Light(.89f,.95f,.91f), Accent(1.f,.65f,.22f), Dark(.008f,.016f,.02f,.85f);
    auto* Font = GEngine->GetMediumFont();
    const auto Line = [this, S, Font, Dark](const FText& Text, float Y, FLinearColor Color, bool bRight = false)
    {
        float W, H;
        GetTextSize(Text.ToString(), W, H, Font, S);
        const float X = bRight ? Canvas->SizeX - 35*S - W : 35*S;
        DrawRect(Dark, X - 12*S, Y - 6*S, W + 24*S, H + 12*S);
        DrawText(Text.ToString(), Color, X, Y, Font, S);
    };
    Line(LOCTEXT("Lab", "SIGNAL FROM THE VOID     /     Испытательный стенд"), 30*S, Accent);
    Line(Task, 62*S, Light);
    const FText Status = Panel->IsTripped() ? LOCTEXT("Fuse", "Сработала защита")
        : Panel->IsMainOn() ? LOCTEXT("Power", "Ввод включён") : LOCTEXT("NoPower", "Ввод отключён");
    Line(FText::Format(LOCTEXT("Demand", "{0}    /    Нагрузка  {1} из {2}"),
        Status, Panel->GetDemand(), Panel->GetCapacity()), 30*S, Accent, true);
    if (!bInside && FVector::DistSquared(Position, Panel->GetActorLocation()) < FMath::Square(245.))
    {
        const auto Caption = [this, S, Font, Dark, Light](const USFVUsePoint* Point, const FText& Text)
        {
            FVector2D Screen;
            if (!PlayerOwner->ProjectWorldLocationToScreen(Point->GetComponentLocation() + FVector(0,0,44), Screen)) return;
            float W, H;
            GetTextSize(Text.ToString(), W, H, Font, S);
            if (Screen.Y < 99*S || Screen.Y > Canvas->SizeY - 95*S
                || Screen.X < W*.5f || Screen.X > Canvas->SizeX - W*.5f) return;
            DrawRect(Dark, Screen.X - W*.5f - 7*S, Screen.Y - 4*S, W + 14*S, H + 8*S);
            DrawText(Text.ToString(), Light, Screen.X - W*.5f, Screen.Y, Font, S);
        };
        Caption(Panel->Main, LOCTEXT("Main", "Ввод"));
        Caption(Panel->Comms, LOCTEXT("Comms", "Связь   6"));
        Caption(Panel->Light, LOCTEXT("Light", "Свет   7"));
        Caption(Panel->ResetPoint, LOCTEXT("Reset", "Вставка"));
    }
    Line(LOCTEXT("Keys", "WASD   Шаг     Shift   Бег     Ctrl   Тихо     Alt   Присесть     P   Пауза     F5   Записать     F9   Загрузить"), Canvas->SizeY - 65*S, Light);
}

#undef LOCTEXT_NAMESPACE
