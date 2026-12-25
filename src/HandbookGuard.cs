using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
using SPTarkov.Server.Core.Models.Spt.Tables;

namespace RetextureGearAndClothing;

/// <summary>
///     The handbook is a list, so a handbook.json in Server Configuration Override replaces it whole, without this mod's items.
///     Puts the missing ones back after it. An entry that file does have for one of these items stays as it is.
/// </summary>
[Injectable(TypePriority = OnLoadOrder.GameCallbacks + 3)]
public class HandbookGuard(ItemLoader items, TemplateTable templates) : IOnLoad
{
    public Task OnLoadAsync(CancellationToken cancellationToken)
    {
        var known = templates.Handbook.Items.Select(entry => entry.Id).ToHashSet();
        templates.Handbook.Items.AddRange(items.Handbook.Where(entry => !known.Contains(entry.Id)));
        return Task.CompletedTask;
    }
}
