using SPTarkov.Server.Core.Models.Spt.Mod;

namespace RetextureGearAndClothing;

public record ModMetadata : IModMetadata
{
    public string ModGuid { get; init; } = "com.zerozero0101.retexture-gear-and-clothing";
    public string Name { get; init; } = "Retextured Gear and Clothing - Multicam and Black";
    public string Author { get; init; } = "zerozero0101";
    public List<string>? Contributors { get; init; }
    public SemanticVersioning.Version Version { get; init; } = new("1.0.0");
    public SemanticVersioning.Range SptVersion { get; init; } = new("~5.0.0");
    public List<string>? Incompatibilities { get; init; }
    public Dictionary<string, SemanticVersioning.Range>? ModDependencies { get; init; }
    public string? Url { get; init; } = "https://github.com/zerozero0101/retextured-gear-and-clothing-multicam-and-black";
    public string License { get; init; } = "MIT";
    public bool HasPrepatcher { get; init; } = false;
}
