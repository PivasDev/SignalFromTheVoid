#include "SFVTravelSubsystem.h"

#include "AssetRegistry/IAssetRegistry.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Player/SFVPlayerController.h"
#include "Save/SFVCheckpoint.h"

void USFVTravelSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &ThisClass::WorldReady);
    GEngine->OnTravelFailure().AddUObject(this, &ThisClass::TravelFailed);
}

void USFVTravelSubsystem::Deinitialize()
{
    FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
    if (GEngine) GEngine->OnTravelFailure().RemoveAll(this);
    PendingSave = nullptr;
    Super::Deinitialize();
}

bool USFVTravelSubsystem::TravelTo(TSoftObjectPtr<UWorld> Map, FName Entrance)
{
    return Request(Map.ToSoftObjectPath(), Entrance, nullptr);
}

bool USFVTravelSubsystem::ResumeCheckpoint(FName Slot)
{
    if (IsTravelling()) return false;
    auto* Saves = GetGameInstance()->GetSubsystem<USFVCheckpointSubsystem>();
    auto* Snapshot = Saves->ReadLatest(Slot);
    if (!Snapshot || !GetWorld()) return false;
    if (Snapshot->Map == USFVCheckpointSubsystem::ChapterPath(GetWorld()))
        return Saves->ApplyCheckpoint(Snapshot);

    const FSoftObjectPath Path(Snapshot->Map + TEXT(".") + FPackageName::GetShortName(Snapshot->Map));
    return Request(Path, NAME_None, Snapshot);
}

bool USFVTravelSubsystem::Request(const FSoftObjectPath& Path, FName Entrance, USFVSaveGame* Snapshot)
{
    if (IsTravelling() || !GetWorld() || GetWorld()->GetNetMode() != NM_Standalone ||
        !Path.IsValid() || !Path.GetSubPathString().IsEmpty()) return false;
    const FString Package = Path.GetLongPackageName();
    if (!FPackageName::IsValidLongPackageName(Package) || !FPackageName::DoesPackageExist(Package)) return false;
    const auto* Registry = IAssetRegistry::Get();
    if (!Registry || Registry->GetAssetByObjectPath(Path).AssetClassPath != UWorld::StaticClass()->GetClassPathName())
        return false;

    Destination = FName(*Package);
    PendingEntrance = Entrance;
    PendingSave = Snapshot;
    bLastSuccess = false;
    UGameplayStatics::OpenLevel(GetWorld(), Destination, true);
    return true;
}

void USFVTravelSubsystem::WorldReady(UWorld* Loaded)
{
    if (!IsTravelling() || !Loaded || Loaded->GetGameInstance() != GetGameInstance()) return;
    bool bSuccess = Destination == FName(*USFVCheckpointSubsystem::ChapterPath(Loaded));
    if (bSuccess && PendingSave)
    {
        bSuccess = GetGameInstance()->GetSubsystem<USFVCheckpointSubsystem>()->ApplyCheckpoint(PendingSave);
        if (auto* PC = Cast<ASFVPlayerController>(Loaded->GetFirstPlayerController()))
            PC->ShowNotice(bSuccess ? NSLOCTEXT("SFV", "Loaded", "Контрольная точка загружена")
                : NSLOCTEXT("SFV", "LoadFailed", "Не удалось загрузить контрольную точку"));
    }
    Finish(bSuccess);
}

void USFVTravelSubsystem::TravelFailed(UWorld* FailedWorld, ETravelFailure::Type FailureType, const FString& Details)
{
    if (IsTravelling() && FailedWorld && FailedWorld->GetGameInstance() == GetGameInstance())
        Finish(false);
}

void USFVTravelSubsystem::Finish(bool bSucceeded)
{
    const FName Completed = Destination;
    PendingSave = nullptr;
    PendingEntrance = Destination = NAME_None;
    bLastSuccess = bSucceeded;
    OnTravelFinished.Broadcast(Completed, bSucceeded);
}
