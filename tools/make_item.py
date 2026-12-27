"""Write the JSON file of a piece of gear or clothing, as a copy of an SPT item with its own ids, name and model.

    python tools/make_item.py gear --spt E:\\SPT --source <item id> --key <key> --name "..." --bundle <bundle key> [--replace OLD=NEW]
        [--flea-price <roubles>] [--trader-offer <trader id>:<loyalty level>:<price>:<RUB|USD|EUR|GP>:<stock>:<buy limit>] [--copy-offers <loyalty level>|original] [--set <property>=<JSON value>]
    python tools/make_item.py clothing --spt E:\\SPT --source <suite id> --key <key> --name "..." --bundle <bundle key> [--arms <bundle key>] [--both-sides] [--model <model id>]
        [--copy-suit-offer [--no-standing] | --suit-offer <trader id>:<player level>:<loyalty level>:<roubles>]

--model takes another model for the same body part, for models without a suite of their own, such as a boss's pants. --replace changes the description, --add adds a sentence to it. --copy-offers copies all offers traders have for the original, at that loyalty level or at their own.
--skip-offer leaves out those that ask for this item. --flea-price also allows an item on the flea that SPT keeps off it. Ids are made from --key: never change a key, profiles store the ids. Reads SPT's own
files only, so changes made by other mods are not in the copy.
"""
import argparse
import hashlib
import json
import os

CURRENCIES = {"RUB": "5449016a4bdc2d6f028b456f", "USD": "5696686a4bdc2da3298b456a", "EUR": "569668774bdc2da2298b4568", "GP": "5d235b4d86f7742e017bc88a"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def stable_id(prefix, text):
    return prefix + hashlib.md5(text.encode()).hexdigest()[:16]


def gear_id(text):
    return stable_id("6b2df000", f"RetextureGearAndClothing:{text}")


def clothing_id(text):
    # The clothing was first part of the Convenience mod, and profiles store these ids
    return stable_id("6b2b9a00", f"Convenience:{text}")


def copied_offers(args, preset):
    """Every trader's offers for the original, at the given loyalty level or at their own."""
    offers = []
    traders = os.path.join(args.spt, "SPT_Runtime", "SPT_Data", "database", "traders")
    for trader in sorted(os.listdir(traders)):
        path = os.path.join(traders, trader, "assort.json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8-sig") as f:
            assort = json.load(f)
        for item in assort["items"]:
            if item["_tpl"] != args.source or item.get("slotId") != "hideout":
                continue
            (cost,) = assort["barter_scheme"][item["_id"]]
            if any(part["_tpl"] in args.skip_offer for part in cost):
                continue
            level = assort["loyal_level_items"][item["_id"]] if args.copy_offers == "original" else int(args.copy_offers)
            offer = {"trader": trader, "loyaltyLevel": level, "cost": cost, "stock": item["upd"]["StackObjectsCount"], "buyLimit": item["upd"].get("BuyRestrictionMax")}
            sold = {part["slotId"].lower(): part["_tpl"] for part in assort["items"] if part.get("parentId") == item["_id"]}
            complete = {part["slotId"]: part["_tpl"] for part in (preset or {"_items": []})["_items"][1:]}
            if any(complete.get(slot) != tpl for slot, tpl in sold.items() if slot in complete) or not set(sold) <= {slot.lower() for slot in complete}:
                raise SystemExit(f"{trader} sells {args.source} with other parts than its preset")
            without = [slot for slot in complete if slot.lower() not in sold]
            if without:
                offer["without"] = without
            offers.append(offer)
    return offers


def link_conflicts():
    """The originals' lists don't know the copies, so two copies have to name each other when their originals can't be worn together."""
    files = {}
    for name in sorted(os.listdir(os.path.join(ROOT, "gear"))):
        with open(os.path.join(ROOT, "gear", name), encoding="utf-8") as f:
            files[name] = json.load(f)
    for a in files.values():
        for b in files.values():
            listed = a["item"]["_props"]["ConflictingItems"]
            if b is not a and b["copyOf"] in listed and b["item"]["_id"] not in listed:
                listed.append(b["item"]["_id"])
    for name, data in files.items():
        write(os.path.join(ROOT, "gear", name), data)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def gear(args, load, texts):
    items = load("templates/items.json")
    # Items that cannot be worn with the source name it in their own list. They don't know the copy, so the copy names them
    conflicts = [other for other, i in items.items() if args.source in (i["_props"].get("ConflictingItems") or [])]
    item = items[args.source]
    item_id = gear_id(f"item:{args.key}")
    item["_id"] = item_id
    item["_name"] += f"_{args.key}"
    item["_props"]["Prefab"] = {"path": args.bundle, "rcid": ""}
    own = item["_props"].get("ConflictingItems") or []
    item["_props"]["ConflictingItems"] = own + [other for other in conflicts if other not in own]
    for slot in item["_props"].get("Slots") or []:
        slot["_id"] = gear_id(f"slot:{args.key}:{slot['_name']}")
        slot["_parent"] = item_id
    for grid in item["_props"].get("Grids") or []:
        grid["_id"] = gear_id(f"grid:{args.key}:{grid['_name']}")
        grid["_parent"] = item_id

    if args.flea_price:
        item["_props"]["CanSellOnRagfair"] = True
    for change in args.set:
        name, value = change.split("=", 1)
        if name not in item["_props"]:
            raise SystemExit(f"{args.source} has no {name}")
        item["_props"][name] = json.loads(value)

    preset = next((p for p in load("globals.json")["ItemPresets"].values() if p.get("_encyclopedia") == args.source), None)
    if preset:
        ids = {part["_id"]: gear_id(f"preset:{args.key}:{part['_id']}") for part in preset["_items"]}
        preset.update(_id=gear_id(f"preset:{args.key}"), _name=args.name, _encyclopedia=item_id, _parent=ids[preset["_parent"]])
        for part in preset["_items"]:
            part["_id"] = ids[part["_id"]]
            if "parentId" in part:
                part["parentId"] = ids[part["parentId"]]
            if part["_tpl"] == args.source:
                part["_tpl"] = item_id

    handbook = next(entry for entry in load("templates/handbook.json")["Items"] if entry["Id"] == args.source)
    data = {
        "name": args.name,
        "shortName": texts[f"{args.source} ShortName"],
        "description": texts[f"{args.source} Description"],
        "handbookCategory": handbook["ParentId"],
        "handbookPrice": handbook["Price"],
        "fleaPrice": args.flea_price or load("templates/prices.json").get(args.source),
        "copyOf": args.source,
        "item": item,
        "preset": preset,
    }
    offers = copied_offers(args, preset) if args.copy_offers else []
    for offer in args.trader_offer:
        trader, level, price, currency, stock, limit = offer.split(":")
        cost = [{"type": "ItemRequirement", "count": float(price), "_tpl": CURRENCIES[currency]}]
        offers.append({"trader": trader, "loyaltyLevel": int(level), "cost": cost, "stock": int(stock), "buyLimit": int(limit)})
    if offers:
        data["traderOffers"] = offers
    return data


def suit_offer(args, load, suite):
    """Entry for the trader's suits.json: the original's conditions, or a player level, loyalty level and price in roubles."""
    if args.copy_suit_offer:
        traders = os.path.join(args.spt, "SPT_Runtime", "SPT_Data", "database", "traders")
        paths = [f"traders/{t}/suits.json" for t in os.listdir(traders) if os.path.exists(os.path.join(traders, t, "suits.json"))]
        # SPT lists some offers twice, with the same conditions
        offer = [offer for path in paths for offer in load(path) if offer["suiteId"] == args.source][-1]
        if args.no_standing:
            offer["requirements"]["standing"] = 0
    else:
        trader, level, loyalty, price = args.suit_offer.split(":")
        cost = {"id": None, "count": int(price), "_tpl": CURRENCIES["RUB"], "onlyFunctional": True, "type": "ItemRequirement"}
        requirements = {
            "loyaltyLevel": int(loyalty), "profileLevel": int(level), "standing": 0, "skillRequirements": [], "questRequirements": [],
            "achievementRequirements": [], "itemRequirements": [cost], "requiredTid": trader, "prestigeLevel": 0,
        }
        offer = {"tid": trader, "isActive": True, "isHiddenInPVE": False, "externalObtain": False, "internalObtain": True, "requirements": requirements}
    return {**offer, "_id": clothing_id(f"offer:{args.key}"), "suiteId": suite["_id"]}


def clothing(args, load, texts):
    customization = load("templates/customization.json")

    def copy(source, kind):
        entry = json.loads(json.dumps(customization[source]))
        entry["_id"] = clothing_id(f"{kind}:{args.key}")
        entry["_name"] += f"_{args.key}"
        if args.both_sides:
            entry["_props"]["Side"] = ["Bear", "Usec"]
        return entry

    suite = copy(args.source, "suite")
    parts = [("Body", "clothing", args.bundle), ("Hands", "hands", args.arms)] if args.arms else [("Feet", "clothing", args.bundle)]
    models = []
    for part, kind, bundle in parts:
        model = copy(args.model or suite["_props"][part], kind)
        if model["_props"]["BodyPart"] != part:
            raise SystemExit(f"{args.model} is not a model for {part}")
        model["_props"]["Prefab"] = {"path": bundle, "rcid": ""}
        suite["_props"][part] = model["_id"]
        models.append(model)
    data = {"name": args.name, "description": args.description or texts[f"{args.source} Description"], "suite": suite, "models": models}
    if args.copy_suit_offer or args.suit_offer:
        data["traderOffer"] = suit_offer(args, load, suite)
    return data


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["gear", "clothing"])
    ap.add_argument("--spt", default=r"E:\SPT")
    ap.add_argument("--source", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--arms")
    ap.add_argument("--both-sides", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--description", help="for clothing, instead of the original's")
    ap.add_argument("--copy-suit-offer", action="store_true")
    ap.add_argument("--no-standing", action="store_true", help="with --copy-suit-offer: drop the standing, the trader's loyalty level already asks for more")
    ap.add_argument("--suit-offer")
    ap.add_argument("--replace", action="append", default=[])
    ap.add_argument("--add")
    ap.add_argument("--flea-price", type=int)
    ap.add_argument("--copy-offers")
    ap.add_argument("--set", action="append", default=[], help="give the copy another value for a property of the original")
    ap.add_argument("--skip-offer", action="append", default=[])
    ap.add_argument("--trader-offer", action="append", default=[])
    args = ap.parse_args(argv)

    def load(name):
        with open(os.path.join(args.spt, "SPT_Runtime", "SPT_Data", "database", *name.split("/")), encoding="utf-8-sig") as f:
            return json.load(f)

    data = (gear if args.kind == "gear" else clothing)(args, load, load("locales/global/en.json"))
    for change in args.replace:
        old, new = change.split("=", 1)
        if old not in data["description"]:
            raise SystemExit(f"'{old}' is not in the description")
        data["description"] = data["description"].replace(old, new)

    if args.add:
        data["description"] = f"{data['description'].rstrip()} {args.add}"

    out = os.path.join(ROOT, args.kind, f"{args.key}.json")
    write(out, data)
    if args.kind == "gear":
        link_conflicts()
    print(out)


if __name__ == "__main__":
    main()
