#if WITH_DEV_AUTOMATION_TESTS

#include "Post56Bounds.h"
#include "SFVPost56Mode.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodySetup.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "Tests/AutomationEditorCommon.h"
#endif

namespace Post56
{
constexpr auto Map = TEXT("/Game/SFV/Production/Chapter01/Checkpoint/QA/L_Post56");
constexpr auto MeshRoot = TEXT("/Game/SFV/Production/Chapter01/Checkpoint/Meshes/");
constexpr double ImportTolerance = .05; // cm, below the smallest authored seam
const FVector Start(790, 0, 93);

struct FShot
{
    const TCHAR* File;
    int32 Leg;
    double TriggerX;
    FVector LookAt;
};

// Release input a few cm before each viewpoint and let CharacterMovement brake.
const FShot Shots[] = {
    {TEXT("Post56_01_Entry.png"),     0,  664, {800, 0, 155}},
    {TEXT("Post56_02_Passage.png"),   1,  950, {1400, -70, 114}},
    {TEXT("Post56_03_FarPortal.png"), 2, 1675, {1400, 0, 104}},
    {TEXT("Post56_04_Trays.png"),     2, 1025, {1000, -300, 130}},
};

class FRun final : public IAutomationLatentCommand
{
public:
    FRun(FAutomationTestBase& InTest, bool bInPIE) : Test(InTest), bPIE(bInPIE),
        bScreens(!bInPIE && FParse::Param(FCommandLine::Get(), TEXT("Post56Screens"))) {}
    bool Update() override;

private:
    FAutomationTestBase& Test;
    bool bPIE;
    TWeakObjectPtr<ASFVPost56Walker> Walker;
    int32 Errors = 0;
    int32 Probes = 0;
    int32 Leg = 0;
    double Deadline = 0;

    const bool bScreens;
    int32 NextShot = 0;
    TOptional<FRotator> SavedLook;
    bool bSavedYaw = false;
    uint64 LookFrame = 0;
    bool bRequested = false;
    FDateTime PreviousWrite;

    bool HoldForShot(APlayerController& PC, double Direction);
    void RestoreLook();

    void Require(bool bOK, const FString& Detail)
    {
        if (bOK) return;
        ++Errors;
        UE_LOG(LogTemp, Display, TEXT("POST56 FAIL %s"), *Detail);
    }

    bool Finish()
    {
        RestoreLook();
        if (bScreens && !Errors)
            Require(NextShot == UE_ARRAY_COUNT(Shots), FString::Printf(TEXT("screens completed=%d"), NextShot));
        const auto Result = FString::Printf(TEXT("POST56 %s %s errors=%d probes=%d legs=%d"),
            bPIE ? TEXT("PIE") : TEXT("Game"), Errors ? TEXT("FAIL") : TEXT("PASS"), Errors, Probes, Leg);
        UE_LOG(LogTemp, Display, TEXT("%s"), *Result);
        if (Errors) Test.AddError(Result);
        return true;
    }

    using FOwners = TMap<FString, AStaticMeshActor*>;
    FOwners Readback(UWorld& World);
    void Query(UWorld& World, const FOwners& Owners);
};

void FRun::RestoreLook()
{
    if (!SavedLook.IsSet() || !Walker.IsValid()) return;
    if (auto* Controller = Walker->GetController())
        Controller->SetControlRotation(SavedLook.GetValue());
    Walker->bUseControllerRotationYaw = bSavedYaw;
    SavedLook.Reset();
}

bool FRun::HoldForShot(APlayerController& PC, double Direction)
{
    if (NextShot >= UE_ARRAY_COUNT(Shots)) return false;
    const FShot& Shot = Shots[NextShot];
    if (Leg != Shot.Leg || (Shot.TriggerX - Walker->GetActorLocation().X) * Direction > 0.) return false;
    if (!Walker->GetVelocity().IsNearlyZero()) return true;

    const FRotator Aim = (Shot.LookAt - Walker->GetPawnViewLocation()).Rotation();
    if (!SavedLook.IsSet())
    {
        SavedLook = PC.GetControlRotation();
        bSavedYaw = Walker->bUseControllerRotationYaw;
        Walker->bUseControllerRotationYaw = false;
        PC.SetControlRotation(Aim);
        LookFrame = GFrameCounter;
        return true;
    }

    // Hold the same view across camera updates and the deferred viewport readback.
    if (GFrameCounter - LookFrame < 8 || FScreenshotRequest::IsScreenshotRequested()) return true;
    const FString Path = FPaths::ScreenShotDir() / Shot.File;
    IFileManager& Files = IFileManager::Get();
    if (!bRequested)
    {
        FVector Eye;
        FRotator View;
        PC.GetPlayerViewPoint(Eye, View);
        if (!View.Equals(Aim, .1) || !Eye.Equals(Walker->GetPawnViewLocation(), .1)) return true;
        PreviousWrite = Files.GetTimeStamp(*Path);
        UE_LOG(LogTemp, Display, TEXT("POST56 request=%s pawn=%s eye=%s view=%s control=%s"),
            *Path, *Walker->GetActorLocation().ToString(), *Eye.ToString(), *View.ToString(),
            *PC.GetControlRotation().ToString());
        FScreenshotRequest::RequestScreenshot(Path, false, false);
        bRequested = true;
        return true;
    }

    const int64 Bytes = Files.FileSize(*Path);
    Require(Bytes > 0 && Files.GetTimeStamp(*Path) != PreviousWrite, TEXT("missing or stale screenshot ") + Path);
    UE_LOG(LogTemp, Display, TEXT("POST56 screen=%s bytes=%lld"), *Path, Bytes);
    bRequested = false;
    ++NextShot;
    RestoreLook();
    return false;
}

FRun::FOwners FRun::Readback(UWorld& World)
{
    int32 Starts = 0;
    for (TActorIterator<APlayerStart> It(&World); It; ++It)
    {
        ++Starts;
        Require(It->GetActorLocation().Equals(Start, ImportTolerance) && It->GetActorRotation().IsNearlyZero(),
            TEXT("PlayerStart ") + It->GetActorTransform().ToString());
    }
    Require(Starts == 1, FString::Printf(TEXT("PlayerStart count=%d"), Starts));

    FOwners Seen;
    int32 Total = 0;
    for (TActorIterator<AStaticMeshActor> It(&World); It; ++It)
    {
        auto* C = It->GetStaticMeshComponent();
        UStaticMesh* Mesh = C->GetStaticMesh();
        const FString Name = GetNameSafe(Mesh);
        const FAssembly* Ref = nullptr;
        for (const auto& Entry : Assemblies)
            if (Name.Equals(Entry.Name, ESearchCase::CaseSensitive)) Ref = &Entry;
        if (!Ref || Seen.Contains(Name))
        {
            Require(false, TEXT("unexpected or duplicate mesh ") + It->GetPathName());
            if (Ref) Seen[Name] = nullptr;
            continue;
        }
        // Ignoring an actor must not hide another primitive on the same actor.
        const TInlineComponentArray<UPrimitiveComponent*> Parts(*It);
        const bool bUnique = Parts.Num() == 1 && Parts[0] == C && C->GetOwner() == *It
            && Mesh->GetPathName().Equals(MeshRoot + Name + TEXT(".") + Name, ESearchCase::CaseSensitive);
        Require(bUnique, It->GetPathName() + TEXT(" components or mesh ") + Mesh->GetPathName());
        Seen.Add(Name, bUnique ? *It : nullptr);
        const FTransform& Pose = C->GetComponentTransform();
        Require(C->Mobility == EComponentMobility::Static && C->IsVisible() && !It->IsHidden()
            && Pose.GetLocation().Equals(Ref->At, ImportTolerance) && Pose.GetRotation().IsIdentity()
            && Pose.GetScale3D().Equals(FVector::OneVector, UE_KINDA_SMALL_NUMBER),
            Name + TEXT(" transform or visibility ") + Pose.ToString());

        const UBodySetup* Body = Mesh->GetBodySetup();
        const int32 Count = Body ? Body->AggGeom.ConvexElems.Num() : 0;
        const bool bSolid = !Ref->Hulls.IsEmpty();
        Require(Count == Ref->Hulls.Num() && (!Body || Body->AggGeom.GetElementCount() == Count),
            FString::Printf(TEXT("%s hulls=%d expected=%d or extra primitives"), *Name, Count, Ref->Hulls.Num()));
        Require(bSolid ? Body && Body->GetCollisionTraceFlag() != CTF_UseComplexAsSimple
            && C->IsQueryCollisionEnabled() && C->GetCollisionObjectType() == ECC_WorldStatic
            && C->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block
            && C->GetCollisionResponseToChannel(ECC_Visibility) == ECR_Block
            : C->GetCollisionEnabled() == ECollisionEnabled::NoCollision,
            Name + TEXT(" collision ") + C->GetCollisionProfileName().ToString());

        TArray<FBox> Actual;
        for (int32 I = 0; I < Count; ++I)
        {
            const auto& Hull = Body->AggGeom.ConvexElems[I];
            FBox Box(ForceInit);
            for (const auto& V : Hull.VertexData)
                Box += Pose.TransformPosition(Hull.GetTransform().TransformPosition(V));
            Require(Box.IsValid != 0, Name + TEXT(" empty convex hull"));
            if (Box.IsValid) Actual.Add(Box);
        }

        double Worst = 0;
        for (int32 I = 0; I < Ref->Hulls.Num(); ++I)
        {
            const auto& Box = Ref->Hulls[I];
            int32 Nearest = INDEX_NONE;
            double Error = DBL_MAX;
            for (int32 J = 0; J < Actual.Num(); ++J)
            {
                const double Delta = FMath::Max((Box.Min - Actual[J].Min).GetAbsMax(),
                    (Box.Max - Actual[J].Max).GetAbsMax());
                if (Delta < Error) { Error = Delta; Nearest = J; }
            }
            if (Nearest == INDEX_NONE) break; // Missing or empty hull already reported.
            Worst = FMath::Max(Worst, Error);
            Require(Error <= ImportTolerance,
                FString::Printf(TEXT("UCX_%s_%02d delta=%.5fcm expected=%s actual=%s"),
                    *Name, I, Error, *Box.ToString(), *Actual[Nearest].ToString()));
            Actual.RemoveAtSwap(Nearest);
        }
        Total += Count;
        UE_LOG(LogTemp, Display, TEXT("POST56 mesh=%s at=%s hulls=%d max_delta=%.6fcm profile=%s"),
            *Name, *Pose.GetLocation().ToString(), Count, Worst, *C->GetCollisionProfileName().ToString());
    }
    Require(Seen.Num() == UE_ARRAY_COUNT(Assemblies) && Total == 65,
        FString::Printf(TEXT("assemblies=%d UCX=%d"), Seen.Num(), Total));
    UE_LOG(LogTemp, Display, TEXT("POST56 readback meshes=%d UCX=%d errors=%d"), Seen.Num(), Total, Errors);
    return Seen;
}

void FRun::Query(UWorld& World, const FOwners& Owners)
{
    const auto* Capsule = Walker->GetCapsuleComponent();
    const FCollisionQueryParams Params(SCENE_QUERY_STAT(Post56Simple), false, Walker.Get());
    const FCollisionResponseParams Response(Capsule->GetCollisionResponseToChannels());
    const auto Trace = [&](FHitResult& Hit, FVector A, FVector B, int HH)
    {
        return HH
            ? World.SweepSingleByChannel(Hit, A, B, FQuat::Identity, ECC_Pawn,
                FCollisionShape::MakeCapsule(34.f, HH), Params, Response)
            : World.LineTraceSingleByChannel(Hit, A, B, ECC_Visibility, Params);
    };
    int32 Ignored = 0, G03Errors = 0;
    bool bLogPoints = false;
    const auto Check = [&](const TCHAR* Group, FVector A, FVector B, int HH,
        const TCHAR* Expected = nullptr, double Coordinate = DBL_MAX)
    {
        FHitResult Hit;
        const bool bHit = Trace(Hit, A, B, HH);
        const auto* C = Cast<UStaticMeshComponent>(Hit.GetComponent());
        const FString Mesh = C ? GetNameSafe(C->GetStaticMesh()) : GetNameSafe(Hit.GetActor());
        // All diagonal probes cross a Y face. The other segments are axial.
        const int32 Axis = A.Y != B.Y ? 1 : A.X != B.X ? 0 : 2;
        const bool bJoint = FCString::Strcmp(Group, TEXT("floor")) == 0 && (A.X == 800 || A.X == 1400)
            && Mesh == TEXT("SM_Returns");
        const bool bOK = Expected ? bHit && !Hit.bStartPenetrating && (Mesh == Expected || bJoint)
            && (Coordinate == DBL_MAX || FMath::Abs(Hit.Location[Axis] - Coordinate) <= .2) : !bHit;
        ++Probes;
        if (!bOK || bLogPoints)
        {
            UE_LOG(LogTemp, Display, TEXT("POST56 point=%d %s %s %s HH%d %s -> %s expected=%s actual=%s centre=%s"),
                Probes, bOK ? TEXT("PASS") : TEXT("FAIL"), Group, HH ? TEXT("Pawn") : TEXT("Visibility"),
                HH, *A.ToString(), *B.ToString(), Expected ? Expected : TEXT("clear"),
                bHit ? *Mesh : TEXT("clear"), *Hit.Location.ToString());
        }
        if (!bOK) ++Errors;

        // Repeat the glass, leafEdge and glassAngle rays even in the leaky
        // controls. Never derive the ignored actor from the original hit.
        if (bLogPoints && Expected && !HH)
        {
            const auto* Owner = Owners.FindRef(Expected);
            FCollisionQueryParams Without = Params;
            if (Owner) Without.AddIgnoredActor(Owner);
            FHitResult Repeat;
            const bool bBlocked = World.LineTraceSingleByChannel(Repeat, A, B, ECC_Visibility, Without);
            const bool bClear = Owner && !bBlocked && (!bHit ||
                (Hit.GetActor() == Owner && C == Owner->GetStaticMeshComponent()));
            ++Ignored;
            if (!bClear) ++G03Errors;
            UE_LOG(LogTemp, Display, TEXT("POST56 g03Ignore=%d %s %s owner=%s actor=%s original=%s repeat=%s"),
                Probes, bClear ? TEXT("PASS") : TEXT("FAIL"), Group, Expected, *GetNameSafe(Owner),
                bHit ? *Mesh : TEXT("clear"), bBlocked ? *GetNameSafe(Repeat.GetActor()) : TEXT("clear"));
        }
    };

    const auto* Wall = TEXT("SM_Fabric");
    const auto* Frame = TEXT("SM_Portals");
    const auto* End = TEXT("SM_Returns");
    const auto* Sill = TEXT("SM_Sash");
    const int32 Before = Errors;
    for (int HH : {88, 90, 0})
    {
        const double R = HH ? 34 : 0;
        for (double Y : {-20., 0., 20.})
        {
            Check(TEXT("start"), {790,Y,93}, {660,Y,93}, HH);
            Check(TEXT("start"), {790,Y,93}, {1780,Y,93}, HH);
            Check(TEXT("axis"), {660,Y,93}, {1780,Y,93}, HH);
            Check(TEXT("axis"), {1780,Y,93}, {660,Y,93}, HH);
        }
        Check(TEXT("west"), {660,0,93}, {550,0,93}, HH, End, 607 + R);
        Check(TEXT("east"), {1780,0,93}, {1910,0,93}, HH, End, 1849 - R);
        Check(TEXT("south"), {1300,-160,93}, {1300,-350,93}, HH, Frame, -304 + R);
        Check(TEXT("north"), {1100,140,93}, {1100,330,93}, HH, Frame, 297 - R);
        Check(TEXT("southBack"), {1300,-400,93}, {1300,-200,93}, HH, Frame, -310 - R);
        Check(TEXT("northBack"), {1100,400,93}, {1100,200,93}, HH, Frame, 303 + R);
        Check(TEXT("sill"), {1070,0,93}, {1070,-330,93}, HH, HH ? Sill : Wall);
        Check(TEXT("wall"), {900,0,93}, {900,330,93}, HH, Wall);
        Check(TEXT("wall"), {950,130,93}, {1500,130,93}, HH, Wall);
        Check(TEXT("wall"), {1630,0,93}, {1630,180,93}, HH, End);
        Check(TEXT("wall"), {690,0,93}, {690,-330,93}, HH, End);
        Check(TEXT("room"), {1100,-200,93}, {1100,205,93}, HH);
        Check(TEXT("room"), {920,-185,93}, {1240,-185,93}, HH);
        Check(TEXT("room"), {1170,155,93}, {970,155,93}, HH);
        for (double X : {800., 1400.})
        {
            Check(TEXT("header"), {X,0,93}, {X,0,255}, HH, Frame, 220 - HH);
            for (double Sign : {-1., 1.})
            {
                const double Y = 30 * Sign;
                Check(TEXT("wall"), {X-100,130*Sign,93}, {X+100,130*Sign,93}, HH, Wall, X-10-R);
                Check(TEXT("jamb"), {X,0,93}, {X,130*Sign,93}, HH, Frame, Sign*(60-R));
                Check(TEXT("edge"), {X-100,Y,93}, {X+100,Y,93}, HH, HH ? Frame : nullptr);
                Check(TEXT("edge"), {X+100,Y,93}, {X-100,Y,93}, HH, HH ? Frame : nullptr);
            }
        }
        for (double X : {900., 1100.})
            Check(TEXT("window"), {X,0,165}, {X,-330,165}, HH, HH ? Sill : End);
    }
    UE_LOG(LogTemp, Display, TEXT("POST56 passage probes=%d errors=%d"), Probes, Errors - Before);

    const int32 BeforeFloor = Errors;
    const int32 FirstFloor = Probes;
    for (int X = 650; X <= 1800; X += 10)
    {
        const double P = X;
        // At a slab joint either of the two flush floor faces can win the trace.
        for (int HH : {0, 88, 90})
        {
            const TCHAR* Floor = X < 800 || X > 1400 ? End : Wall;
            Check(TEXT("floor"), {P,0,110}, {P,0,HH ? 70. : -10.}, HH, Floor, HH);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("POST56 floor probes=%d errors=%d"), Probes - FirstFloor, Errors - BeforeFloor);

    // Sample inside the old pane and in the side, top and bottom gaps.
    // At Z <= 102 the projecting sill would hide a leak in the glass itself.
    bLogPoints = true;
    const int32 BeforeGlass = Errors;
    const int32 First = Probes;
    for (double X : {900., 1100.})
        for (double Offset : {-69.5, -65., 0., 65., 69.5})
            for (double Z : {102.5, 104., 165., 236., 239.5})
            {
                const FVector A(X + Offset, 0, Z), B(X + Offset, -350, Z);
                Check(TEXT("glass"), A, B, 0, End, -299.5);
                Check(TEXT("glass"), B, A, 0, End, -300.5);
            }
    UE_LOG(LogTemp, Display, TEXT("POST56 glass probes=%d errors=%d"), Probes - First, Errors - BeforeGlass);

    // G02 CanUse uses a simple Visibility trace ignoring the pawn. These are
    // geometry probes only. The eye-to-target rays fit even the 185 cm default.
    const int32 BeforeLeaf = Errors;
    const int32 FirstLeaf = Probes;
    for (double Side : {-1., 1.})
    {
        const double X = Side < 0 ? 1300. : 1100.;
        for (bool bInside : {true, false})
        {
            const double From = Side * (bInside ? 200. : 370.);
            const double To = Side * (bInside ? 370. : 200.);
            const double Face = Side < 0 ? (bInside ? -304. : -310.) : (bInside ? 297. : 303.);
            // Halfway across each old 0.5 cm jamb gap, then the 1 cm
            // horizontal gaps. Stay off the jambs, header and floor.
            for (double DX : {-59.75, 59.75})
                Check(TEXT("leafEdge"), {X+DX,From,165}, {X+DX,To,130}, 0, Frame, Face);
            for (double Z : {.5, 219.5})
                Check(TEXT("leafEdge"), {X,From,Z}, {X,To,Z}, 0, Frame, Face);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("POST56 leafEdge probes=%d errors=%d"), Probes - FirstLeaf, Errors - BeforeLeaf);

    // At Y=-300 each ray crosses the centre or an old side gap. Over the
    // entire wall depth (-310..-290) it stays within +/-69 of the centre.
    const int32 BeforeAngle = Errors;
    const int32 FirstAngle = Probes;
    for (double X : {900., 1100.})
        for (double Offset : {-65., 0., 65.})
        {
            const double DX = Offset < 0 ? -32. : 32.;
            const double NearX = X + Offset - DX, FarX = X + Offset + DX;
            Check(TEXT("glassAngle"), {NearX,-220,165}, {FarX,-380,130}, 0, End, -299.5);
            Check(TEXT("glassAngle"), {FarX,-380,165}, {NearX,-220,130}, 0, End, -300.5);
        }
    UE_LOG(LogTemp, Display, TEXT("POST56 glassAngle probes=%d errors=%d"), Probes - FirstAngle, Errors - BeforeAngle);

    // Model.py wicket(): front lip, tray surface, slot and just above the
    // slot. The last ray ends above the card on the second tray.
    const int32 BeforeTray = Errors;
    const int32 FirstTray = Probes;
    const auto Trays = [](double EyeZ, const auto& Sample)
    {
        for (double X : {900., 1100.})
        {
            Sample({X,-150,EyeZ}, {X,-272,104});
            Sample({X-40,-150,EyeZ}, {X,-285,104});
            Sample({X+40,-150,EyeZ}, {X,-294,107});
            Sample({X,-150,EyeZ}, {X,-298,115});
        }
        Sample({1115,-150,EyeZ}, {1115,-274,104.5});
    };
    Trays(165., [&](FVector A, FVector B) { Check(TEXT("tray"), A, B, 0); });
    UE_LOG(LogTemp, Display, TEXT("POST56 tray probes=%d errors=%d"), Probes - FirstTray, Errors - BeforeTray);

    // Keep the measured floor clearance in both poses. Crouch is a shape
    // query only, with G03 eye offset 44 cm above the capsule centre.
    const double FloorZ = Walker->GetCharacterMovement()->CurrentFloor.HitResult.ImpactPoint.Z;
    const double BaseZ = Walker->GetActorLocation().Z - Capsule->GetScaledCapsuleHalfHeight();
    const double StandingEyeZ = Walker->GetPawnViewLocation().Z;
    if (FMath::Abs(FloorZ) > .2 || FMath::Abs(BaseZ - FloorZ - 2.15) > ImportTolerance
        || FMath::Abs(StandingEyeZ - BaseZ - 160.) > ImportTolerance)
        ++G03Errors;
    const auto Eye = [&](int HH) { return HH == 88 ? StandingEyeZ : BaseZ + HH + 44.; };
    int32 Extra = 0;
    const auto Clear = [&](const TCHAR* Group, int HH, bool bPawn, FVector A, FVector B)
    {
        FHitResult Hit;
        const bool bHit = Trace(Hit, A, B, bPawn ? HH : 0);
        ++Extra;
        if (bHit) ++G03Errors;
        UE_LOG(LogTemp, Display, TEXT("POST56 g03Probe=%d %s %s %s HH%d %s -> %s actual=%s"),
            Extra, bHit ? TEXT("FAIL") : TEXT("PASS"), Group, bPawn ? TEXT("Pawn") : TEXT("Visibility"),
            HH, *A.ToString(), *B.ToString(), bHit ? *GetNameSafe(Hit.GetActor()) : TEXT("clear"));
    };
    for (int HH : {88, 56})
        for (double Y : {-20., 0., 20.})
            for (bool bForward : {true, false})
            {
                const double A = bForward ? 660. : 1780., B = bForward ? 1780. : 660.;
                Clear(TEXT("axis"), HH, true, {A,Y,BaseZ+HH}, {B,Y,BaseZ+HH});
                Clear(TEXT("axis"), HH, false, {A,Y,Eye(HH)}, {B,Y,Eye(HH)});
            }
    const int32 AxisCount = Extra;
    for (int HH : {88, 56})
        Trays(Eye(HH), [&](FVector A, FVector B) { Clear(TEXT("tray"), HH, false, A, B); });
    if (Ignored != 128 || AxisCount != 24 || Extra - AxisCount != 18) ++G03Errors;
    UE_LOG(LogTemp, Display, TEXT("POST56 g03 ignored=%d axis=%d tray=%d errors=%d"),
        Ignored, AxisCount, Extra - AxisCount, G03Errors);
    Errors += G03Errors;
}

bool FRun::Update()
{
    const double Now = FPlatformTime::Seconds();
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* PC = World ? World->GetFirstPlayerController() : nullptr;
    auto* Player = PC ? PC->GetPawn<ASFVPost56Walker>() : nullptr;
    if (Deadline == 0)
    {
        if (!Player || !World->HasBegunPlay() || !Player->GetCharacterMovement()->CurrentFloor.IsWalkableFloor())
        {
            if (Now - StartTime < 60.) return false;
            Require(false, TEXT("timeout waiting for map, possessed walker and walkable floor"));
            return Finish();
        }
        const FString Package = UWorld::RemovePIEPrefix(World->GetOutermost()->GetName());
        Require(Package == Map && World->WorldType == (bPIE ? EWorldType::PIE : EWorldType::Game),
            TEXT("wrong world ") + Package);
        if (Errors) return Finish();

        Walker = Player;
        const auto* C = Player->GetCapsuleComponent();
        const auto* M = Player->GetCharacterMovement();
        const FVector P = Player->GetActorLocation();
        Require(FVector::Dist2D(P, Start) < .1 && !PC->IsMoveInputIgnored(), TEXT("spawn/input ") + P.ToString());
        Require(C->GetScaledCapsuleRadius() == 34 && C->GetScaledCapsuleHalfHeight() == 88
            && C->IsQueryCollisionEnabled() && C->GetCollisionObjectType() == ECC_Pawn
            && C->GetCollisionResponseToChannel(ECC_WorldStatic) == ECR_Block
            && C->GetCollisionResponseToChannel(ECC_WorldDynamic) == ECR_Block
            && M->MaxWalkSpeed == 220 && M->MaxStepHeight == 45
            && FMath::IsNearlyEqual(M->GetWalkableFloorZ(), .71f, UE_KINDA_SMALL_NUMBER), TEXT("G02 profile"));
        UE_LOG(LogTemp, Display, TEXT("POST56 map=%s spawn=%s radius=%.1f HH=%.1f step=%.1f floorZ=%.3f"),
            *Package, *P.ToString(), C->GetScaledCapsuleRadius(), C->GetScaledCapsuleHalfHeight(),
            M->MaxStepHeight, M->GetWalkableFloorZ());
        Query(*World, Readback(*World));
        if (bScreens && (!FApp::CanEverRender() || !IFileManager::Get().MakeDirectory(*FPaths::ScreenShotDir(), true)))
        {
            Require(false, TEXT("Post56Screens needs rendering and a writable screenshot directory"));
            return Finish();
        }
        Deadline = Now + 30.;
    }

    if (!Player || Player != Walker.Get())
    {
        Require(false, TEXT("lost possessed walker"));
        return Finish();
    }

    // First back off the start threshold. Then traverse both portals in both
    // directions, using only input to the original possessed Character.
    static const double Targets[] = {660, 1780, 660};
    const auto* Move = Player->GetCharacterMovement();
    const FVector P = Player->GetActorLocation();
    const double Direction = Leg == 1 ? 1. : -1.;
    const bool bGround = Move->IsMovingOnGround() && Move->CurrentFloor.IsWalkableFloor()
        && FMath::Abs(Move->CurrentFloor.HitResult.ImpactPoint.Z) < .2 && FMath::Abs(P.Z - 90.) < 3.5;
    if (!bGround || FMath::Abs(P.Y) > 1 || Now > Deadline)
    {
        Require(false, FString::Printf(TEXT("leg=%d target=%.0f pos=%s grounded=%d timeout=%d"),
            Leg + 1, Targets[Leg], *P.ToString(), bGround, Now > Deadline));
        return Finish();
    }
    if (bScreens && HoldForShot(*PC, Direction)) return false;
    if ((Targets[Leg] - P.X) * Direction <= 4.)
    {
        UE_LOG(LogTemp, Display, TEXT("POST56 leg=%d target=%.0f pos=%s grounded=1 PASS"),
            Leg + 1, Targets[Leg], *P.ToString());
        if (++Leg == UE_ARRAY_COUNT(Targets)) return Finish();
        Deadline = Now + 30.;
        return false;
    }
    Player->AddMovementInput(FVector::ForwardVector, Direction);
    return false;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPost56GameTest, "Post56.Game",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FPost56GameTest::RunTest(const FString& Parameters)
{
    ADD_LATENT_AUTOMATION_COMMAND(Post56::FRun(*this, false));
    return true;
}

#if WITH_EDITOR
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPost56PIETest, "Post56.PIE",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPost56PIETest::RunTest(const FString& Parameters)
{
    ADD_LATENT_AUTOMATION_COMMAND(FEditorLoadMap(Post56::Map));
    ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
    ADD_LATENT_AUTOMATION_COMMAND(Post56::FRun(*this, true));
    ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
    return true;
}
#endif
#endif
