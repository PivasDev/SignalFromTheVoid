#include "SFVLabMode.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Production/Interaction/SFVControl.h"
#include "UObject/ConstructorHelpers.h"

#define LOCTEXT_NAMESPACE "SFVLab"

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
    };
    Lamp({-120,25,270}, {.72f,.88f,1.f}, 2400.f);
    Lamp({400,-120,255}, {1.f,.74f,.46f}, 1700.f);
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
}

void ASFVLabHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || UGameplayStatics::IsGamePaused(this)) return;
    const auto* Facts = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    const FText Task = !Facts->Has(TEXT("Lab.Release"))
        ? LOCTEXT("First", "01    Снимите блокировку на левом щите")
        : !Facts->Has(TEXT("Lab.Route"))
        ? LOCTEXT("Second", "02    Поднимите рычаг на правом щите")
        : LOCTEXT("Third", "03    Запишите точку, измените положение рычага и восстановите запись");
    const float S = FMath::Clamp(FMath::Min(Canvas->SizeX/1280.f, Canvas->SizeY/720.f), .65f, 2.5f);
    const FLinearColor Light(.89f,.95f,.91f), Accent(1.f,.65f,.22f), Dark(.008f,.016f,.02f,.85f);
    auto* Font = GEngine->GetMediumFont();
    const auto Line = [this, S, Font, Dark](FText Text, float Y, FLinearColor Color)
    {
        float W, H;
        GetTextSize(Text.ToString(), W, H, Font, S);
        DrawRect(Dark, 23*S, Y - 6*S, W + 24*S, H + 12*S);
        DrawText(Text.ToString(), Color, 35*S, Y, Font, S);
    };
    Line(LOCTEXT("Lab", "SIGNAL FROM THE VOID     /     Испытательный стенд"), 30*S, Accent);
    Line(Task, 62*S, Light);
    Line(LOCTEXT("Keys", "WASD   Шаг     Shift   Бег     Ctrl   Тихо     Alt   Присесть     P   Пауза     F5   Записать     F9   Загрузить"), Canvas->SizeY - 65*S, Light);
}

#undef LOCTEXT_NAMESPACE
