namespace FarmTycoon
{
    /// <summary>7-day daily reward streak (SPEC_V2 §4). Days are UTC days; missing a day restarts at day 1.</summary>
    public static class DailySystem
    {
        /// <summary>The streak day the player gets if they claim today (1..7).</summary>
        public static int NextDay(GameState s, long today)
        {
            if (s.lastDailyClaimDay > 0 && s.lastDailyClaimDay == today - 1 && s.dailyStreak >= 1)
                return s.dailyStreak % Database.DailyCoins.Length + 1;
            return 1;
        }

        public static bool ClaimedToday(GameState s, long today) { return s.lastDailyClaimDay == today && s.dailyStreak >= 1; }

        public static void Fill(GameState s, long today, DailyRewardInfo info)
        {
            bool claimed = ClaimedToday(s, today);
            info.claimableToday = !claimed;
            info.streakDay = claimed ? s.dailyStreak : NextDay(s, today);
            info.coins = Database.DailyCoins;
            info.day7Wood = Database.DailyDay7Wood;
        }
    }
}
