using System.Text.Json.Serialization;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.Server.Core.Models.Eft.Common.Tables;
using SPTarkov.Server.Core.Models.Spt.Mod;

namespace RetextureGearAndClothing;

/// <summary>One file in the gear folder. The data has the same form as in SPT_Data</summary>
public record GearFile
{
    [JsonPropertyName("name")]
    public required string Name { get; init; }

    [JsonPropertyName("shortName")]
    public required string ShortName { get; init; }

    [JsonPropertyName("description")]
    public required string Description { get; init; }

    [JsonPropertyName("handbookCategory")]
    public required string HandbookCategory { get; init; }

    [JsonPropertyName("handbookPrice")]
    public required double HandbookPrice { get; init; }

    [JsonPropertyName("fleaPrice")]
    public double? FleaPrice { get; init; }

    /// <summary>The original. Slots and containers treat this item like it</summary>
    [JsonPropertyName("copyOf")]
    public required MongoId CopyOf { get; init; }

    /// <summary>Entry for templates/items.json</summary>
    [JsonPropertyName("item")]
    public required TemplateItem Item { get; init; }

    /// <summary>Entry for ItemPresets in globals.json: the complete item with its built-in parts and plates</summary>
    [JsonPropertyName("preset")]
    public Preset? Preset { get; init; }

    [JsonPropertyName("traderOffers")]
    public List<TraderOffer> TraderOffers { get; init; } = [];

    public LocaleDetails Texts => new()
    {
        Name = Name,
        ShortName = ShortName,
        Description = Description,
    };
}

/// <summary>A trader sells the item for money or other items</summary>
public record TraderOffer
{
    [JsonPropertyName("trader")]
    public required MongoId Trader { get; init; }

    [JsonPropertyName("loyaltyLevel")]
    public required int LoyaltyLevel { get; init; }

    /// <summary>What the player gives, in the form of barter_scheme in a trader's assort.json. Money is an item too</summary>
    [JsonPropertyName("cost")]
    public required List<BarterScheme> Cost { get; init; }

    [JsonPropertyName("stock")]
    public required int Stock { get; init; }

    /// <summary>Per restock. Nothing means no limit</summary>
    [JsonPropertyName("buyLimit")]
    public int? BuyLimit { get; init; }

    /// <summary>Slots of the preset that are empty in this offer, for example those of the plates</summary>
    [JsonPropertyName("without")]
    public HashSet<string> Without { get; init; } = [];
}

/// <summary>One file in the clothing folder</summary>
public record ClothingFile
{
    [JsonPropertyName("name")]
    public required string Name { get; init; }

    [JsonPropertyName("description")]
    public required string Description { get; init; }

    /// <summary>Entry for templates/customization.json that the player picks</summary>
    [JsonPropertyName("suite")]
    public required CustomizationItem Suite { get; init; }

    /// <summary>Entries for the models it uses: pants, or a top and its arms in first person</summary>
    [JsonPropertyName("models")]
    public required List<CustomizationItem> Models { get; init; }

    /// <summary>Entry for a trader's suits.json. Without one the clothing is unlocked for free</summary>
    [JsonPropertyName("traderOffer")]
    public Suit? TraderOffer { get; init; }
}
