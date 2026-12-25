using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.Server.Core.Services.Bot;

namespace RetextureGearAndClothing;

/// <summary>
///     PMCs from level 15 pick gear from everything that fits their vest, and bots pick some weapon parts the same way. The
///     server builds those lists once and keeps them, so taking this mod's items out of them keeps them off bots, also after a
///     config preset is applied while the server runs.
/// </summary>
[Injectable(TypePriority = OnLoadOrder.PostLoad + 1)]
public class BotGearGuard(ItemLoader items, TemplateTable templates, BotEquipmentModPoolService modPools) : IOnLoad
{
    public Task OnLoadAsync(CancellationToken cancellationToken)
    {
        if (items.Gear.Count == 0)
        {
            return Task.CompletedTask;
        }

        foreach (var tpl in templates.Items.Keys.Where(tpl => !items.Gear.Contains(tpl)))
        {
            foreach (var pool in modPools.GetModsForGearSlot(tpl).Values.Concat(modPools.GetModsForWeaponSlot(tpl).Values))
            {
                pool.ExceptWith(items.Gear);
            }
        }

        return Task.CompletedTask;
    }
}
