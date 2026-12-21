// Silence Desk - Noise Area Intraday Momentum (Zarattini, Aziz & Barbon 2024), max 2 trades per day.
// Research and backtest: trading-desk/research/INTRADAY_ACADEMIC.md
//
// SETUP (NinjaTrader 8):
//   Instrument : NQ or MNQ (also tested on ES-like S&P data)
//   Chart      : 1 Minute, Trading hours template "CME US Index Futures RTH" (09:30-16:00 ET)
//   Run on the SIM account first. Paper only until the forward test agrees with the backtest.
//
// RULES (exactly as backtested):
//   sigma(m)  = average over the last 14 sessions of |Close(m)/Open(09:30) - 1| at the same minute m of the session
//   Upper     = max(today's open, yesterday's 16:00 close) * (1 + sigma(m))
//   Lower     = min(today's open, yesterday's 16:00 close) * (1 - sigma(m))
//   Checks    : only on bars that close at :00 and :30, from 10:00 to 15:30
//   Entry     : close above Upper -> long ; close below Lower -> short   (max 2 entries per day)
//   Stop      : long = max(Upper, VWAP), short = min(Lower, VWAP); re-computed every 30 minutes;
//               exit at the check if the close is beyond the stop; the stop order protects in between
//   Exit      : flat at 15:59 ET. No targets.
#region Using declarations
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.Strategies;
#endregion

namespace NinjaTrader.NinjaScript.Strategies
{
    public class NoiseAreaMomentum : Strategy
    {
        private TimeZoneInfo eastern;
        private readonly List<double[]> history = new List<double[]>();
        private double[] today;
        private DateTime sessionDate = DateTime.MinValue;
        private double dayOpen = double.NaN, prevClose = double.NaN, lastClose16 = double.NaN;
        private double cumPV, cumV, stopPrice;
        private int tradesToday;

        [NinjaScriptProperty, Range(1, int.MaxValue), Display(Name = "Contracts", Order = 1, GroupName = "Parameters")]
        public int Contracts { get; set; }

        [NinjaScriptProperty, Range(1, 5), Display(Name = "Max trades per day", Order = 2, GroupName = "Parameters")]
        public int MaxTradesPerDay { get; set; }

        [NinjaScriptProperty, Range(5, 60), Display(Name = "Lookback days", Order = 3, GroupName = "Parameters")]
        public int LookbackDays { get; set; }

        [NinjaScriptProperty, Range(0.1, 5.0), Display(Name = "Band multiplier", Order = 4, GroupName = "Parameters")]
        public double BandMult { get; set; }

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Name = "NoiseAreaMomentum";
                Description = "Noise-area intraday momentum, max 2 trades/day (Silence Desk).";
                Calculate = Calculate.OnBarClose;
                EntriesPerDirection = 1;
                EntryHandling = EntryHandling.AllEntries;
                IsExitOnSessionCloseStrategy = true;
                ExitOnSessionCloseSeconds = 60;
                BarsRequiredToTrade = 0;
                Contracts = 1;
                MaxTradesPerDay = 2;
                LookbackDays = 14;
                BandMult = 1.0;
            }
            else if (State == State.DataLoaded)
            {
                eastern = TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time");
            }
        }

        // minute of the session at which this bar OPENED (NinjaTrader stamps bars with their close time)
        private int SessionMinute(DateTime et)
        {
            return (int)Math.Round((et.TimeOfDay - new TimeSpan(9, 30, 0)).TotalMinutes) - 1;
        }

        protected override void OnBarUpdate()
        {
            if (BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;

            DateTime et = TimeZoneInfo.ConvertTime(Time[0], Core.Globals.GeneralOptions.TimeZoneInfo, eastern);
            int m = SessionMinute(et);
            if (m < 0 || m > 389) return;

            // ---- new session ----
            if (et.Date != sessionDate)
            {
                if (today != null && !double.IsNaN(dayOpen) && today[385] > 0)
                {
                    history.Add(today);
                    if (history.Count > LookbackDays) history.RemoveAt(0);
                }
                prevClose = lastClose16;
                sessionDate = et.Date;
                today = new double[390];
                dayOpen = double.NaN;
                cumPV = 0; cumV = 0; tradesToday = 0;
            }
            if (m == 0) dayOpen = Open[0];
            if (double.IsNaN(dayOpen)) return;              // session started mid-way: skip the day

            today[m] = Math.Abs(Close[0] / dayOpen - 1.0);
            double tp = (High[0] + Low[0] + Close[0]) / 3.0;
            cumPV += tp * Volume[0]; cumV += Volume[0];
            double vwap = cumV > 0 ? cumPV / cumV : Close[0];
            if (m == 389) lastClose16 = Close[0];

            // ---- flat at 15:59 ----
            if (m >= 389)
            {
                if (Position.MarketPosition == MarketPosition.Long) ExitLong("EOD", "");
                if (Position.MarketPosition == MarketPosition.Short) ExitShort("EOD", "");
                return;
            }

            if (history.Count < 10 || double.IsNaN(prevClose)) return;
            if (m < 30 || (m + 1) % 30 != 0) return;        // only bars closing at :00 / :30, from 10:00

            double sigma = 0; int n = 0;
            foreach (double[] d in history) { sigma += d[m]; n++; }
            sigma = BandMult * sigma / n;
            double upper = Math.Max(dayOpen, prevClose) * (1 + sigma);
            double lower = Math.Min(dayOpen, prevClose) * (1 - sigma);

            if (Position.MarketPosition == MarketPosition.Long)
            {
                stopPrice = Math.Max(upper, vwap);
                if (Close[0] < stopPrice) ExitLong("Trail", "");
                else SetStopLoss(CalculationMode.Price, stopPrice);
            }
            else if (Position.MarketPosition == MarketPosition.Short)
            {
                stopPrice = Math.Min(lower, vwap);
                if (Close[0] > stopPrice) ExitShort("Trail", "");
                else SetStopLoss(CalculationMode.Price, stopPrice);
            }
            else if (tradesToday < MaxTradesPerDay)
            {
                if (Close[0] > upper)
                {
                    stopPrice = Math.Max(upper, vwap);
                    if (stopPrice >= Close[0]) stopPrice = Close[0] * (1 - 0.002);
                    SetStopLoss(CalculationMode.Price, stopPrice);
                    EnterLong(Contracts, "NoiseLong");
                    tradesToday++;
                }
                else if (Close[0] < lower)
                {
                    stopPrice = Math.Min(lower, vwap);
                    if (stopPrice <= Close[0]) stopPrice = Close[0] * (1 + 0.002);
                    SetStopLoss(CalculationMode.Price, stopPrice);
                    EnterShort(Contracts, "NoiseShort");
                    tradesToday++;
                }
            }
        }
    }
}
