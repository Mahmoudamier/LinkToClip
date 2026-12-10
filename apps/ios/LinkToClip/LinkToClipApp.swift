import SwiftUI

@main
struct LinkToClipApp: App {
    var body: some Scene {
        WindowGroup {
            HomeView()
                .environment(\.layoutDirection, .rightToLeft)
                .tint(Theme.brand)
        }
    }
}
