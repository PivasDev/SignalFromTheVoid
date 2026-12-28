#pragma once

#include "CoreMinimal.h"

namespace Post56
{
// World cm in UCX suffix order. Fixed reference from R03 Source.json and the
// 65 FBX boxes. Returns 09/10 span the rough window openings and the two
// fixed leaves (Portals 09/13) span their 120 x 220 cm clear openings.
// The importer may reorder hulls, so the test matches geometry one-to-one.
static const FBox Fabric[] = {
    {FVector{800, -300, -14}, FVector{1400, 300, 0}},
    {FVector{800, -300, 320}, FVector{1400, 300, 332}},
    {FVector{790, -300, 0}, FVector{810, -100, 320}},
    {FVector{790, -100, 221.6}, FVector{810, 100, 320}},
    {FVector{790, 61.6, 0}, FVector{810, 100, 221.6}},
    {FVector{790, -100, 0}, FVector{810, -61.6, 221.6}},
    {FVector{790, 100, 0}, FVector{810, 300, 320}},
    {FVector{830, -310, 0}, FVector{970, -290, 100}},
    {FVector{800, -310, 240}, FVector{1000, -290, 320}},
    {FVector{800, -310, 0}, FVector{830, -290, 240}},
    {FVector{970, -310, 0}, FVector{1000, -290, 240}},
    {FVector{800, 290, 0}, FVector{1000, 310, 320}},
    {FVector{1030, -310, 0}, FVector{1170, -290, 100}},
    {FVector{1000, -310, 240}, FVector{1200, -290, 320}},
    {FVector{1000, -310, 0}, FVector{1030, -290, 240}},
    {FVector{1170, -310, 0}, FVector{1200, -290, 240}},
    {FVector{1000, 290, 221.6}, FVector{1200, 310, 320}},
    {FVector{1000, 290, 0}, FVector{1038.4, 310, 221.6}},
    {FVector{1161.6, 290, 0}, FVector{1200, 310, 221.6}},
    {FVector{1200, -310, 221.6}, FVector{1400, -290, 320}},
    {FVector{1200, -310, 0}, FVector{1238.4, -290, 221.6}},
    {FVector{1361.6, -310, 0}, FVector{1400, -290, 221.6}},
    {FVector{1200, 290, 0}, FVector{1400, 310, 320}},
    {FVector{1390, -300, 0}, FVector{1410, -100, 320}},
    {FVector{1390, -100, 221.6}, FVector{1410, 100, 320}},
    {FVector{1390, 61.6, 0}, FVector{1410, 100, 221.6}},
    {FVector{1390, -100, 0}, FVector{1410, -61.6, 221.6}},
    {FVector{1390, 100, 0}, FVector{1410, 300, 320}},
};

static const FBox Returns[] = {
    {FVector{582, -290, -12}, FVector{800, 290, 0}},
    {FVector{582, 280, 0}, FVector{800, 300, 320}},
    {FVector{582, -300, 0}, FVector{800, -280, 320}},
    {FVector{572, -290, 0}, FVector{592, 290, 320}},
    {FVector{792, -612, -12}, FVector{1398, -300, 0}},
    {FVector{1400, -163, -12}, FVector{1870, 163, 0}},
    {FVector{1400, 153, 0}, FVector{1870, 173, 320}},
    {FVector{1400, -173, 0}, FVector{1870, -153, 320}},
    {FVector{1860, -163, 0}, FVector{1880, 163, 320}},
    {FVector{830, -300.5, 100}, FVector{970, -299.5, 240}}, // UCX_SM_Returns_09 sealed
    {FVector{1030, -300.5, 100}, FVector{1170, -299.5, 240}}, // UCX_SM_Returns_10 sealed
    {FVector{1458, 130.5, 0}, FVector{1482, 155.5, 266}},
    {FVector{1457, 125.5, 0}, FVector{1483, 130.5, 158}},
    {FVector{1458, -155.5, 0}, FVector{1482, -130.5, 266}},
    {FVector{1457, -130.5, 0}, FVector{1483, -125.5, 158}},
    {FVector{1708, 130.5, 0}, FVector{1732, 155.5, 266}},
    {FVector{1707, 125.5, 0}, FVector{1733, 130.5, 158}},
    {FVector{1708, -155.5, 0}, FVector{1732, -130.5, 266}},
    {FVector{1707, -130.5, 0}, FVector{1733, -125.5, 158}},
    {FVector{1849, -77, 0}, FVector{1865, 77, 230}},
    {FVector{591, -77, 0}, FVector{607, 77, 230}},
};

static const FBox Portals[] = {
    {FVector{787, 60, 0}, FVector{813, 61.6, 220}},
    {FVector{787, -61.6, 0}, FVector{813, -60, 220}},
    {FVector{787, -70, 220}, FVector{813, 70, 226}},
    {FVector{1387, 60, 0}, FVector{1413, 61.6, 220}},
    {FVector{1387, -61.6, 0}, FVector{1413, -60, 220}},
    {FVector{1387, -70, 220}, FVector{1413, 70, 226}},
    {FVector{1238.4, -313, 0}, FVector{1240, -287, 220}},
    {FVector{1360, -313, 0}, FVector{1361.6, -287, 220}},
    {FVector{1230, -313, 220}, FVector{1370, -287, 226}},
    {FVector{1240, -310, 0}, FVector{1360, -304, 220}}, // UCX_SM_Portals_09
    {FVector{1038.4, 287, 0}, FVector{1040, 313, 220}},
    {FVector{1160, 287, 0}, FVector{1161.6, 313, 220}},
    {FVector{1030, 287, 220}, FVector{1170, 313, 226}},
    {FVector{1040, 297, 0}, FVector{1160, 303, 220}}, // UCX_SM_Portals_13
};

static const FBox Sash[] = {
    {FVector{819, -301, 96.6}, FVector{981, -259, 102}},
    {FVector{1019, -301, 96.6}, FVector{1181, -259, 102}},
};

struct FAssembly
{
    const TCHAR* Name;
    FVector At;
    TConstArrayView<FBox> Hulls;
};

static const FAssembly Assemblies[] = {
    {TEXT("SM_Fabric"),  {1100, 0, -14}, Fabric},
    {TEXT("SM_Returns"), {1226, -163, -12}, Returns},
    {TEXT("SM_Portals"), {1100, 0, 0}, Portals},
    {TEXT("SM_Sash"),    {1000, -286, 56.599998474121094}, Sash},
    {TEXT("SM_Windows"), {1000, -300, 108}, {}}
};
}
