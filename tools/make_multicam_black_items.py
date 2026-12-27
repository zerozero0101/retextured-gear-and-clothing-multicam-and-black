"""Write the gear and clothing files of the second MultiCam Black batch and the plain black pieces.

    python tools/make_multicam_black_items.py --spt E:\\SPT

The offers are the original's, all at loyalty level 4 (OFFERS) or at their own (OWN_LEVELS), except where a line says otherwise.
"""
import argparse

import make_item
from build_texture_bundles import PIECES, own_key

RAGMAN = "5ac3b934156ae10c4430e83c"
PEACEKEEPER = "5935c25fb3acc3127c3d8cd9"
REF = "6617beeaa9cfa777ca915b7c"
ALTYN_SHIELD = "5aa7e373e5b5b000137b76f0"
MCB = "MultiCam Black"
SLIM_DIARY = "590c651286f7741e566b6461"
OFFERS = ["--copy-offers", "4"]
OWN_LEVELS = ["--copy-offers", "original"]

# key: source, name, change of the description, offers
GEAR = {
    "osprey_mk4a_p_multicam_black": ("60a3c68c37ea821725773ef5", f"CQC Osprey MK4A plate carrier (Protection, {MCB})", ["--add", f"{MCB} version."], OFFERS),
    "osprey_mk4a_p_black": ("60a3c68c37ea821725773ef5", "CQC Osprey MK4A plate carrier (Protection, Black)", ["--add", "Black version."], OFFERS),
    "6b43_multicam_black": ("545cdb794bdc2d3a198b456a", f"6B43 Zabralo-Sh body armor ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "6b45_assault_multicam_black": ("68948b118c57a8a52301d7ae", f"6B45 armored rig (Assault, {MCB})", ["--replace", f"EMR camouflage version={MCB} version"], OFFERS),
    "6b45_multicam_black": ("68948a95d8f2b85fb705e2a6", f"6B45 body armor ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "iotv_gen4_full_multicam_black": ("5b44cd8b86f774503d30cba2", f"IOTV Gen4 body armor (Full Protection Kit, {MCB})", ["--add", f"{MCB} version."], OFFERS),
    # Ragman's own price for this one is 4 billion roubles. This is Ref's in SPT 4.1.7, 42.2 GP coins at 7500 each
    "iotv_gen4_mobility_multicam_black": ("5b44d0de86f774503d30cba8", f"IOTV Gen4 body armor (High Mobility Kit, {MCB})", ["--add", f"{MCB} version."], ["--trader-offer", f"{RAGMAN}:4:316500:RUB:660000:2"]),
    "caiman_multicam_black": ("68a9b3ca0a9c4f9398032c46", f"Galvion Caiman Hybrid helmet ({MCB})", ["--replace", f"MultiCam camouflage version={MCB} version"], OFFERS),
    "caiman_applique_multicam_black": ("68a9b601863d2a71fa0494ae", f"Galvion Caiman Hybrid Ballistic Applique ({MCB})", ["--replace", f"MultiCam camouflage version={MCB} version"], OFFERS),
    "caiman_mandible_multicam_black": ("68a9b6c8d3a061d8b6058346", f"Galvion Caiman Hybrid Ballistic Mandible Guard ({MCB})", ["--replace", f"MultiCam camouflage version={MCB} version"], OFFERS),
    "ulach_multicam_black": ("68bee2d9af253218c00ebbb4", f"HighCom Striker ULACH IIIA helmet ({MCB})", ["--replace", f"Spray painted in a green camouflage={MCB} version"], OFFERS),
    "altyn_cover_multicam_black": ("6a82dce8385a6cfafe0d4fa9", f"Altyn helmet cover ({MCB})", ["--replace", f"Black version={MCB} version"], ["--trader-offer", f"{RAGMAN}:4:73227:RUB:660000:3"]),
    "altyn_shield_multicam_black": (ALTYN_SHIELD, f"Altyn helmet face shield ({MCB})", ["--add", f"{MCB} version."], OFFERS + ["--skip-offer", ALTYN_SHIELD]),
    "blackjack_50_multicam_black": ("5c0e774286f77468413cc5b2", f"Mystery Ranch Blackjack 50 backpack ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "trooper_35_multicam_black": ("639346cc1c8f182ad90c8972", f"Tasmanian Tiger Trooper 35 backpack ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "6sh118_multicam_black": ("5df8a4d786f77412672a1e3b", f"6Sh118 raid backpack ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "blackrock_multicam_black": ("5648a69d4bdc2ded0b8b457b", f"BlackRock chest rig ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "blackrock_black": ("5648a69d4bdc2ded0b8b457b", "BlackRock chest rig (Black)", ["--add", "Black version."], OFFERS),
    "fleece_beanie_multicam_black": ("5aa2ba19e5b5b00014028f4e", f"Tactical fleece beanie ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "fleece_beanie_black": ("5aa2ba19e5b5b00014028f4e", "Tactical fleece beanie (Black)", ["--add", "Black version."], OFFERS),
    # 1 is the model of the Shemagh (Green), 2 that of the Shemagh (Tan)
    "shemagh_1_multicam_black": ("5ab8f85d86f7745cd93a1cf5", f"Shemagh ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "shemagh_1_black": ("5ab8f85d86f7745cd93a1cf5", "Shemagh (Black)", ["--add", "Black version."], OFFERS),
    "shemagh_2_multicam_black": ("5b4325355acfc40019478126", f"Shemagh ({MCB})", ["--add", f"{MCB} version."], OFFERS),
    "shemagh_2_black": ("5b4325355acfc40019478126", "Shemagh (Black)", ["--add", "Black version."], OFFERS),
    "da_bastion_multicam_black": ("5ea17ca01412a1425304d1c0", f"Diamond Age Bastion helmet ({MCB})", ["--add", f"{MCB} version."], OWN_LEVELS),
    # No trader sells the original
    "comtac_6_multicam_black": ("66b5f6985891c84aab75ca76", f"Peltor ComTac VI headset ({MCB})", ["--replace", f"Coyote Brown version={MCB} version"], []),
    "condor_black": ("603409c80ca681766b6a0fb2", "NPP KlASS Condor glasses (Black)", ["--add", "Black version."], OWN_LEVELS + ["--skip-offer", SLIM_DIARY]),
    # White phosphor like the PVS-31A, less noise, half the dark edge. Dollars and Ref only, without the three barters
    "gpnvg18_black": (
        "5c0558060db834001b735271", "L3Harris GPNVG-18 night vision goggles (Black)",
        ["--add", "Black version with white phosphor tubes.", "--set", 'Color={"r": 95, "g": 255, "b": 236, "a": 254}', "--set", "NoiseIntensity=0.015", "--set", "MaskSize=1.1"],
        OWN_LEVELS + [part for barter in ("59f32bb586f774757e1e8442", "5d1b376e86f774252519444e", "5c052fb986f7746b2101e909") for part in ("--skip-offer", barter)],
    ),
    # A request, not a real version. Noise and dark edge like the GPNVG-18 (Black). No trader sells the original: same offers as that one
    "pvs31a_red": (
        "689b889473ebd6871805edd6", "L3Harris PVS-31A (Red Fiction)",
        ["--add", "Fictional version with red coated lenses.", "--set", "NoiseIntensity=0.015", "--set", "MaskSize=1.435"],
        ["--trader-offer", f"{PEACEKEEPER}:4:1851.62:USD:610000:1", "--trader-offer", f"{REF}:3:71.29:GP:155000:2"],
    ),
}
# key: source, name, offer. The game sells clothing only to the sides it names, so the USEC pieces name both
CLOTHING = {
    "usec_legionnaire_multicam_black": ("68dbb43cb59e2c0b7e08e4e1", f"USEC Legionnaire {MCB}", ["--both-sides", "--suit-offer", f"{RAGMAN}:30:3:2500000"]),
    "bear_tigr_multicam_black": ("5e9dcb8386f774054b6f79a9", f"BEAR TIGR {MCB}", ["--suit-offer", f"{RAGMAN}:30:3:2800000"]),
    "predator_multicam_black": ("64ef3fa81a5f313cb144bf89", f"Predator Upper {MCB}", ["--copy-suit-offer", "--no-standing"]),
    "bear_senezh_multicam_black": ("6945419bbea259180a06f6b2", f"BEAR Senezh {MCB}", ["--suit-offer", f"{RAGMAN}:30:3:2000000"]),
    "usec_standard_multicam_black": ("5cde9e957d6c8b0474535da7", f"USEC Standard {MCB}", ["--both-sides", "--suit-offer", f"{RAGMAN}:30:3:2000000"]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spt", default=r"E:\SPT")
    spt = ap.parse_args().spt
    for key, (source, name, description, offers) in GEAR.items():
        make_item.main(["gear", "--spt", spt, "--source", source, "--key", key, "--name", name, "--bundle", own_key(key), *description, *offers])
    for key, (source, name, offer) in CLOTHING.items():
        arms = ["--arms", own_key(key + "_arms")] if key + "_arms" in PIECES else []
        make_item.main(["clothing", "--spt", spt, "--source", source, "--key", key, "--name", name, "--bundle", own_key(key), *arms, *offer])


if __name__ == "__main__":
    main()
