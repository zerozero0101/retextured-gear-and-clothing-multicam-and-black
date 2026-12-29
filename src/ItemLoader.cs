using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using SPTarkov.Common.Models.Logging;
using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
using SPTarkov.Server.Core.Helpers.Server;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Eft.Common.Tables;
using SPTarkov.Server.Core.Models.Enums;
using SPTarkov.Server.Core.Models.Spt.Config;
using SPTarkov.Server.Core.Models.Spt.Mod;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.Server.Core.Services.Modding.Custom;
using SPTarkov.Server.Core.Utils;

namespace RetextureGearAndClothing;

/// <summary>
///     Adds the items in the gear and clothing folders. Runs before SPT's own database changes and before ServerOverrides and
///     Server Configuration Override, so all of them treat these items like SPT's own and win over the files.
/// </summary>
[Injectable(InjectionType.Singleton, TypePriority = OnLoadOrder.GameCallbacks - 1)]
public class ItemLoader(
    ISptLogger<ItemLoader> logger,
    ModHelper modHelper,
    JsonUtil json,
    CustomItemService customItemService,
    TemplateTable templates,
    GlobalTable globals,
    LocaleTable locales,
    TradersTable traders,
    ItemConfig itemConfig,
    PmcConfig pmcConfig
) : IOnLoad
{
    private readonly string _folder = modHelper.GetAbsolutePathToModFolder(Assembly.GetExecutingAssembly());
    private readonly List<HandbookItem> _handbook = [];
    private readonly List<(MongoId Original, MongoId Copy)> _copies = [];

    /// <summary>Gear this mod has added</summary>
    public HashSet<MongoId> Gear { get; } = [];

    /// <summary>Handbook entries of that gear</summary>
    public IReadOnlyList<HandbookItem> Handbook => _handbook;

    public async Task OnLoadAsync(CancellationToken cancellationToken)
    {
        var gear = await AddFiles<GearFile>("gear", AddGear, cancellationToken);
        FitLikeOriginals();
        var clothing = await AddFiles<ClothingFile>("clothing", AddClothing, cancellationToken);
        logger.Success($"[Retexture] {gear} gear and {clothing} clothing items added");
    }

    private async Task<int> AddFiles<T>(string folder, Action<T> add, CancellationToken cancellationToken)
    {
        var count = 0;
        foreach (var path in Directory.GetFiles(System.IO.Path.Combine(_folder, folder), "*.json").Order(StringComparer.Ordinal))
        {
            try
            {
                add(await json.DeserializeFromFileAsync<T>(path, cancellationToken) ?? throw new InvalidOperationException("the file is empty"));
                count++;
            }
            catch (Exception e)
            {
                logger.Error($"[Retexture] {folder}/{System.IO.Path.GetFileName(path)} not added: {e.Message}");
            }
        }

        return count;
    }

    private void AddGear(GearFile file)
    {
        var id = file.Item.Id;
        RequireBundle(file.Item.Properties?.Prefab?.Path);
        FollowArmorRule(file);
        var result = customItemService.CreateItem(
            new NewItemDetails
            {
                NewItem = file.Item,
                AddToHandbook = true,
                HandbookParentId = file.HandbookCategory,
                HandbookPriceRoubles = file.HandbookPrice,
                AddToFleaPriceDb = file.FleaPrice is not null,
                FleaPriceRoubles = file.FleaPrice,
                Locales = new Dictionary<string, LocaleDetails> { ["en"] = file.Texts }, // SPT uses it for every language
            }
        );
        if (!result.Success)
        {
            throw new InvalidOperationException(string.Join("; ", result.Errors ?? []));
        }

        if (file.Preset is { } preset)
        {
            globals.ItemPresets.Add(preset.Id, preset);
        }

        for (var i = 0; i < file.TraderOffers.Count; i++)
        {
            AddTraderOffer(file, file.TraderOffers[i], i);
        }

        Gear.Add(id);
        _copies.Add((file.CopyOf, id));
        _handbook.Add(templates.Handbook.Items.Last());

        // For the player only: no scav case, airdrops, daily quests or cultist circle, and no PMC loot
        itemConfig.RewardItemBlacklist.Add(id);
        pmcConfig.GlobalLootBlacklist.Add(id);
    }

    /// <summary>
    ///     An armored rig can be worn with body armor if its original can. Mods that change this, like SVM, have already run and
    ///     did not see this mod's items. A rig that is allowed in its own file stays allowed.
    /// </summary>
    private void FollowArmorRule(GearFile file)
    {
        if (
            file.Item.Properties is { BlocksArmorVest: true } properties
            && templates.Items.TryGetValue(file.CopyOf, out var original)
            && original.Properties?.BlocksArmorVest == false
        )
        {
            properties.BlocksArmorVest = false;
        }
    }

    /// <summary>
    ///     A slot that takes the original takes the copy, on SPT's items and on this mod's own: parts of helmets can be mixed.
    ///     A container that refuses the original refuses the copy.
    /// </summary>
    private void FitLikeOriginals()
    {
        foreach (var properties in templates.Items.Values.Select(item => item.Properties))
        {
            var slots = (properties?.Slots ?? []).SelectMany(slot => slot.Properties.Filters).Select(filter => filter.Filter);
            var grids = (properties?.Grids ?? []).SelectMany(grid => grid.Properties?.Filters ?? []);
            foreach (var list in slots.Concat(grids.SelectMany(filter => new[] { filter.Filter, filter.ExcludedFilter })))
            {
                list?.UnionWith(_copies.Where(pair => list.Contains(pair.Original)).Select(pair => pair.Copy).ToList());
            }
        }
    }

    private void AddTraderOffer(GearFile file, TraderOffer offer, int number)
    {
        // Built from the preset, so the built-in parts are in it. The ids must be the same after every restart
        var parts = (file.Preset?.Items ?? [new Item { Id = file.Item.Id, Template = file.Item.Id }])
            .Where(part => part.SlotId is null || !offer.Without.Contains(part.SlotId))
            .ToList();
        var key = number == 0 ? $"{offer.Trader}" : $"{offer.Trader}:{number}";
        var ids = parts.ToDictionary(part => part.Id.ToString(), part => OfferId($"{key}:{part.Id}"));
        var root = ids[parts[0].Id.ToString()];
        var assort = traders[offer.Trader].Assort!;
        assort.Items!.Add(
            new Item
            {
                Id = root,
                Template = file.Item.Id,
                ParentId = "hideout",
                SlotId = "hideout",
                Upd = new Upd
                {
                    StackObjectsCount = offer.Stock,
                    UnlimitedCount = true,
                    BuyRestrictionMax = offer.BuyLimit,
                    BuyRestrictionCurrent = offer.BuyLimit is null ? null : 0,
                },
            }
        );
        assort.Items.AddRange(
            parts.Skip(1).Select(part => new Item
            {
                Id = ids[part.Id.ToString()],
                Template = part.Template,
                ParentId = ids[part.ParentId!].ToString(),
                SlotId = part.SlotId,
            })
        );
        assort.BarterScheme[root] = [offer.Cost];
        assort.LoyalLevelItems[root] = offer.LoyaltyLevel;
    }

    private static MongoId OfferId(string key)
    {
        var hash = MD5.HashData(Encoding.UTF8.GetBytes($"RetextureGearAndClothing:offer:{key}"));
        return new MongoId("6b2df000" + Convert.ToHexStringLower(hash)[..16]);
    }

    private void AddClothing(ClothingFile file)
    {
        file.Models.ForEach(model => RequireBundle((model.Properties.Prefab?.Value as Prefab)?.Path));
        foreach (var entry in file.Models.Prepend(file.Suite))
        {
            templates.Customization.Add(entry.Id, entry);
        }

        if (file.TraderOffer is { } offer)
        {
            traders[offer.Tid].Suits!.Add(offer);
        }
        else
        {
            // Unlocks every profile has. Nothing is written to the profile itself
            templates.CustomisationStorage.Add(
                new CustomisationStorage
                {
                    Id = file.Suite.Id,
                    Source = CustomisationSource.DEFAULT,
                    Type = CustomisationType.SUITE,
                }
            );
        }

        foreach (var language in locales.Global.Values)
        {
            language.AddTransformer(texts =>
            {
                if (texts is not null)
                {
                    texts[$"{file.Suite.Id} Name"] = file.Name;
                    texts[$"{file.Suite.Id} ShortName"] = "";
                    texts[$"{file.Suite.Id} Description"] = file.Description;
                }

                return texts;
            });
        }
    }

    private void RequireBundle(string? bundle)
    {
        if (bundle is null || !File.Exists(System.IO.Path.Combine(_folder, "bundles", bundle)))
        {
            throw new FileNotFoundException($"{bundle ?? "model"} is missing from the mod's bundles folder");
        }
    }
}
