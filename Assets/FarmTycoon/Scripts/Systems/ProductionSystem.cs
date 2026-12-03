namespace FarmTycoon
{
    /// <summary>Producer cycle logic, shared by the live tick and the offline simulation.</summary>
    public static class ProductionSystem
    {
        public const double MaxOfflineSeconds = 2 * 60 * 60;

        public static bool IsProducer(BuildingState b, out BuildingDef def)
        {
            def = b != null ? Database.GetBuilding(b.defId) : null;
            return def != null && def.kind == BuildingKind.Producer && def.recipe != null;
        }

        /// <summary>Starts a cycle at startTime if inputs are in storage and the buffer has room. Consumes inputs.</summary>
        public static bool TryStartCycle(GameState s, BuildingState b, BuildingDef def, double startTime)
        {
            if (b.producing) return false;
            var r = def.recipe;
            if (b.storedOutput + r.output.amount > Database.ProducerOutputCap(b.level)) return false;
            if (!Economy.HasItems(s, r.inputs)) return false;
            Economy.RemoveItems(s, r.inputs);
            b.producing = true;
            b.cycleStart = startTime;
            b.cycleEnd = startTime + BoostSystem.Duration(s, startTime, Database.ProducerCycleSeconds(def, b.level));
            return true;
        }

        /// <summary>Live tick. Completes a finished cycle and starts the next one if possible.</summary>
        public static bool Tick(GameState s, BuildingState b, BuildingDef def, double now, ref bool inventoryChanged)
        {
            bool changed = false;
            if (b.producing && now >= b.cycleEnd)
            {
                b.producing = false;
                b.storedOutput += def.recipe.output.amount;
                changed = true;
            }
            if (!b.producing && TryStartCycle(s, b, def, now))
            {
                changed = true;
                if (def.recipe.inputs != null && def.recipe.inputs.Length > 0) inventoryChanged = true;
            }
            return changed;
        }

        /// <summary>Simulates whole cycles that happened while the game was closed (max 2 hours).</summary>
        public static void SimulateOffline(GameState s, double lastSave, double now)
        {
            if (lastSave <= 0 || now <= lastSave) return;
            double limit = System.Math.Min(now, lastSave + MaxOfflineSeconds);
            for (int i = 0; i < s.buildings.Count; i++)
            {
                var b = s.buildings[i];
                BuildingDef def;
                if (!IsProducer(b, out def)) continue;

                double t = lastSave;
                if (b.producing)
                {
                    if (b.cycleEnd > now) continue; // still running
                    b.producing = false;
                    b.storedOutput += def.recipe.output.amount;
                    t = System.Math.Max(b.cycleEnd, lastSave);
                }
                int guard = 0;
                while (t < limit && guard++ < 10000)
                {
                    if (!TryStartCycle(s, b, def, t)) break;
                    if (b.cycleEnd > now) break; // remains producing
                    b.producing = false;
                    b.storedOutput += def.recipe.output.amount;
                    t = b.cycleEnd;
                }
            }
        }
    }
}
