using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using Heroes.StormReplayParser;
using Heroes.StormReplayParser.MessageEvent;

public static class Chat
{
    static object Row(ChatMessage message, string channel)
    {
        var sender = message.MessageSender;
        return new {
            loop = message.Timestamp.Ticks / (TimeSpan.TicksPerSecond / 16),
            id = sender?.ToonHandle?.ToString() ?? "",
            name = sender?.Name ?? "",
            team = sender == null ? -1 : (int)sender.Team,
            channel,
            text = message.Text
        };
    }

    public static int Main(string[] args)
    {
        try
        {
            var opts = new ParseOptions {
                AllowPTR = true,
                ShouldParseTrackerEvents = false,
                ShouldParseTrackerUnitEvents = false,
                ShouldKeepGameEvents = false,
                ShouldParseGameEvents = true,
                ShouldParseMessageEvents = true
            };
            using var file = File.OpenRead(args.Single());
            var result = StormReplay.Parse(file, opts);
            var replay = result.Replay;
            if (result.Status != StormReplayParseStatus.Success || replay?.TeamChatMessages == null)
                return 1;

            // Game events contain both teams. The message stream repeats the
            // local team's lines at slightly different times, so keep it separate.
            var output = new {
                teams = replay.TeamChatMessages.Select(m => Row(m, "Allies")),
                local = replay.ChatMessages?.OfType<ChatMessage>().Select(m => Row(m, m.MessageTarget.ToString()))
            };
            JsonSerializer.Serialize(Console.OpenStandardOutput(), output);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex.GetType().Name);
            return 1;
        }
    }
}
