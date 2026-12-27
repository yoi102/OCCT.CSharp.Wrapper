using System.Windows;

namespace OcctSamples.Viewer;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        var application = new Application();
        application.Run(new ViewerWindow());
    }
}
