using System.Text.Json.Nodes;
using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Spt.Mod;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.Server.Core.Services.Bot;
using SPTarkov.Server.Core.Services.Ragfair;
using SPTarkov.Server.Core.Utils;

namespace TestDump;

public record ModMetadata : IModMetadata
{
    public string ModGuid { get; init; } = "com.zerozero0101.retexture-gear-and-clothing.testdump";
    public string Name { get; init; } = "TestDump";
    public string Author { get; init; } = "zerozero0101";
    public List<string>? Contributors { get; init; }
    public SemanticVersioning.Version Version { get; init; } = new("1.0.0");
    public SemanticVersioning.Range SptVersion { get; init; } = new("~5.0.0");
    public List<string>? Incompatibilities { get; init; }
    public Dictionary<string, SemanticVersioning.Range>? ModDependencies { get; init; }
    public string? Url { get; init; }
    public string License { get; init; } = "MIT";
    public bool HasPrepatcher { get; init; } = false;
}

/// <summary>
///     Test server only. gear.txt compares the retextured gear with the originals. moved.txt lists everything with an id of the
///     Convenience mod, clothing included, to compare two versions of the mods with each other.
/// </summary>
[Injectable(TypePriority = OnLoadOrder.PostLoad + 1000)]
public class Dump(
    TemplateTable templates,
    GlobalTable globals,
    LocaleTable locales,
    TradersTable traders,
    RagfairOfferService offers,
    BotEquipmentModPoolService modPools,
    JsonUtil json
) : IOnLoad
{
    private const string Gear = "6b2df000";
    private const string Convenience = "6b2b9a00";

    public Task OnLoadAsync(CancellationToken cancellationToken)
    {
        var folder = System.IO.Path.GetDirectoryName(typeof(Dump).Assembly.Location)!;
        var texts = locales.Global["en"].Value!;

        using (var log = new StreamWriter(System.IO.Path.Combine(folder, "moved.txt")))
        {
            var lines = new List<string>();
            lines.AddRange(templates.Items.Values.Where(i => Has(i.Id, Convenience)).Select(i => $"item {json.Serialize(i)}"));
            lines.AddRange(templates.Customization.Values.Where(c => Has(c.Id, Convenience)).Select(c => $"clothing {json.Serialize(c)}"));
            lines.AddRange(templates.CustomisationStorage.Where(c => Has(c.Id, Convenience)).Select(c => $"unlocked {json.Serialize(c)}"));
            lines.AddRange(globals.ItemPresets.Values.Where(p => Has(p.Id, Convenience)).Select(p => $"preset {json.Serialize(p)}"));
            lines.AddRange(texts.Where(t => t.Key.StartsWith(Convenience)).Select(t => $"text {t.Key}: {t.Value}"));
            lines.AddRange(
                traders.SelectMany(t =>
                    (t.Value.Assort?.Items ?? []).Where(i => Has(i.Id, Convenience)).Select(i => $"offer {t.Key} {json.Serialize(i)}")
                )
            );
            lines.Order(StringComparer.Ordinal).ToList().ForEach(log.WriteLine);
        }

        using (var log = new StreamWriter(System.IO.Path.Combine(folder, "gear.txt")))
        {
            var originals = Directory.GetFiles(System.IO.Path.Combine(folder, "..", "RetextureGearAndClothing", "gear"), "*.json")
                .Select(path => JsonNode.Parse(File.ReadAllText(path))!)
                .ToDictionary(file => new MongoId((string)file["item"]!["_id"]!), file => new MongoId((string)file["copyOf"]!));
            foreach (var item in templates.Items.Values.Where(i => Has(i.Id, Gear)).ToList())
            {
                var source = templates.Items[originals[item.Id]];
                log.WriteLine($"\n== {item.Id} '{texts[$"{item.Id} Name"]}' / '{texts[$"{item.Id} ShortName"]}' <- {source.Id} '{texts[$"{source.Id} Name"]}'");
                Compare(log, "", JsonNode.Parse(json.Serialize(source)!), JsonNode.Parse(json.Serialize(item)!));
                foreach (var id in new[] { source.Id, item.Id })
                {
                    var list = offers.GetOffers().Where(o => o.Items![0].Template == id).ToList();
                    log.WriteLine($"  {id}: handbook {templates.Handbook.Items.Single(h => h.Id == id).Price}, flea price {templates.Prices.GetValueOrDefault(id)}, flea offers {list.Count}, items per offer {string.Join(",", list.Select(o => o.Items!.Count).Distinct())}, cost {list.Select(o => o.RequirementsCost).DefaultIfEmpty(0).Min():0}-{list.Select(o => o.RequirementsCost).DefaultIfEmpty(0).Max():0}");
                    log.WriteLine($"    in slots of {templates.Items.Values.Count(i => (i.Properties?.Slots ?? []).Any(s => s.Properties.Filters.Any(f => f.Filter.Contains(id))))} items, in conflict lists of {templates.Items.Values.Count(i => i.Properties?.ConflictingItems?.Contains(id) == true)}, in bot part lists {templates.Items.Keys.SelectMany(i => modPools.GetModsForGearSlot(i).Values).Count(p => p.Contains(id))}, in quests {templates.Quests.Count(q => json.Serialize(q.Value)!.Contains(id.ToString()))}");
                }

                log.WriteLine($"  same slots and containers as the original: {Places(source.Id).SequenceEqual(Places(item.Id))}, {Places(item.Id).Count}: {string.Join(", ", Places(item.Id).Where(p => Has(p[..24], Gear)))}");
                var plates = item.Properties!.Slots!.Where(s => s.Name!.EndsWith("_plate")).Select(s => $"{s.Name}: {string.Join(", ", s.Properties.Filters.First().Filter.Where(f => Has(f, Convenience)).Select(f => texts[$"{f} Name"]))}");
                log.WriteLine($"  Convenience plates that fit: {string.Join("; ", plates)}");
            }

            // The last two are the references for prices: 6B45 body armor (EMR) and Ops-Core FAST MT (Urban Tan)
            foreach (var id in templates.Items.Keys.Where(i => Has(i, Gear)).Concat([new MongoId("68948a95d8f2b85fb705e2a6"), new MongoId("5ac8d6885acfc400180ae7b0")]).ToList())
            {
                foreach (var sellers in offers.GetOffers().Where(o => o.Items![0].Template == id).GroupBy(o => traders.ContainsKey(o.User!.Id) ? $"trader {traders[o.User.Id].Base?.Nickname}" : "other players"))
                {
                    log.WriteLine($"  flea {texts[$"{id} Name"]}: {sellers.Key}, {sellers.Count()} offers, {sellers.Min(o => o.RequirementsCost):0}-{sellers.Max(o => o.RequirementsCost):0}");
                }
            }

            foreach (var (id, trader) in traders)
            {
                foreach (var root in (trader.Assort?.Items ?? []).Where(i => Has(i.Template, Gear)))
                {
                    var parts = trader.Assort!.Items!.Where(i => i.ParentId == root.Id.ToString()).Select(i => $"{i.SlotId}={i.Template}");
                    log.WriteLine($"\n== {trader.Base?.Nickname} {id} sells {json.Serialize(root)}, level {trader.Assort.LoyalLevelItems[root.Id]}, price {json.Serialize(trader.Assort.BarterScheme[root.Id])}, parts {string.Join(", ", parts)}");
                }
            }

            foreach (var preset in globals.ItemPresets.Values.Where(p => Has(p.Id, Gear)))
            {
                log.WriteLine($"\n== preset {json.Serialize(preset)}");
                log.WriteLine($"  parents ok: {preset.Items.Skip(1).All(i => i.ParentId == preset.Parent.ToString())}, parts fit: {preset.Items.Skip(1).All(i => templates.Items[preset.Items[0].Template].Properties!.Slots!.Single(s => s.Name!.Equals(i.SlotId, StringComparison.OrdinalIgnoreCase)).Properties.Filters.First().Filter.Contains(i.Template))}");
            }
        }

        return Task.CompletedTask;
    }

    /// <summary>Every slot that takes the item, and every container that names it</summary>
    private List<string> Places(MongoId id) =>
        templates.Items.Values.SelectMany(i =>
            (i.Properties?.Slots ?? [])
                .Where(s => s.Properties.Filters.Any(f => f.Filter?.Contains(id) == true)).Select(s => $"{i.Id} {s.Name}")
                .Concat((i.Properties?.Grids ?? []).SelectMany(g => g.Properties?.Filters ?? []).SelectMany(f => new[]
                {
                    f.Filter?.Contains(id) == true ? $"{i.Id} takes" : "",
                    f.ExcludedFilter?.Contains(id) == true ? $"{i.Id} refuses" : "",
                }).Where(p => p != ""))
        ).Order(StringComparer.Ordinal).ToList();

    private static bool Has(MongoId id, string prefix) => id.ToString().StartsWith(prefix);

    private static void Compare(StreamWriter log, string path, JsonNode? a, JsonNode? b)
    {
        if (JsonNode.DeepEquals(a, b))
        {
            return;
        }

        if (a is JsonObject x && b is JsonObject y)
        {
            foreach (var key in x.Select(p => p.Key).Union(y.Select(p => p.Key)))
            {
                Compare(log, $"{path}.{key}", x[key], y[key]);
            }
        }
        else if (a is JsonArray p && b is JsonArray q && p.Count == q.Count)
        {
            for (var i = 0; i < p.Count; i++)
            {
                Compare(log, $"{path}[{i}]", p[i], q[i]);
            }
        }
        else
        {
            log.WriteLine($"  {path}: {a?.ToJsonString() ?? "none"} -> {b?.ToJsonString() ?? "none"}");
        }
    }
}
