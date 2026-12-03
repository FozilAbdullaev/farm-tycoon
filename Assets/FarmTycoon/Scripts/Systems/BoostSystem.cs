namespace FarmTycoon
{
    /// <summary>
    /// Speed boost ×2 (SPEC_V2 §3). Scheme: game logic keeps ABSOLUTE UTC end times; the boost window
    /// [now, boostUntil) is folded into those end times when they are computed, so nothing has to happen on expiry
    /// and offline catch-up stays exact.
    ///  - A timer of real length d starting at t with boost time left L = max(0, boostUntil - t) needs
    ///      d/2        if d &lt;= 2L   (finishes inside the boost window), else
    ///      d - L      (L seconds of the window count double, the rest runs at normal speed).
    ///  - On activation, every timer already running is re-based the same way from "now" for its remaining time,
    ///    and its start time is moved so the progress fraction stays continuous (bars don't jump).
    ///  - Re-activation while active is refused (keeps the math single-window).
    /// </summary>
    public static class BoostSystem
    {
        public static bool IsActive(GameState s, double now) { return s != null && now < s.boostUntil; }

        /// <summary>Real seconds needed for d seconds of game time starting at 'start'.</summary>
        public static double Duration(GameState s, double start, double d)
        {
            if (s == null || d <= 0) return d;
            double left = s.boostUntil - start;
            if (left <= 0) return d;
            double f = Database.BoostFactor;
            return d <= f * left ? d / f : d - (f - 1) * left;
        }

        /// <summary>Re-bases a running timer [start,end) after a boost starts at now. Keeps progress continuous.</summary>
        public static void Rebase(GameState s, double now, ref double start, ref double end)
        {
            if (end <= now || end <= start) return;
            double remaining = end - now;
            double p = (now - start) / (end - start);
            if (p < 0) p = 0;
            double newRemaining = Duration(s, now, remaining);
            end = now + newRemaining;
            if (p < 0.999) start = end - newRemaining / (1 - p);
        }

        /// <summary>Starts the boost window and shortens every running crop/producer timer.</summary>
        public static void Activate(GameState s, double now)
        {
            s.boostUntil = now + Database.BoostSeconds;
            for (int i = 0; i < s.buildings.Count; i++)
            {
                var b = s.buildings[i];
                var def = Database.GetBuilding(b.defId);
                if (def == null) continue;
                if (def.kind == BuildingKind.Field && !string.IsNullOrEmpty(b.cropId))
                    Rebase(s, now, ref b.plantTime, ref b.readyTime);
                else if (def.kind == BuildingKind.Producer && b.producing)
                    Rebase(s, now, ref b.cycleStart, ref b.cycleEnd);
            }
        }
    }
}
