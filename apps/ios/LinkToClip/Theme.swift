import SwiftUI

enum AppConfig {
    /// Change this to your deployed API (the same server that serves the website).
    static let defaultAPIBase = "https://api.linktoclip.example.com"
    static let repository = URL(string: "https://github.com/Mahmoudamier/LinkToClip")!
    static let appVersion = "1.1.1"
}

enum Theme {
    static let brand = Color(red: 14 / 255, green: 124 / 255, blue: 107 / 255)
    static let brandDeep = Color(red: 10 / 255, green: 97 / 255, blue: 84 / 255)
    static let accent = Color(red: 240 / 255, green: 165 / 255, blue: 44 / 255)
    static let success = Color(red: 23 / 255, green: 128 / 255, blue: 95 / 255)
    static let danger = Color(red: 200 / 255, green: 68 / 255, blue: 60 / 255)
    static let card = Color(.secondarySystemGroupedBackground)
    static let page = Color(.systemGroupedBackground)
}

extension View {
    func cardStyle() -> some View {
        self
            .padding(16)
            .background(Theme.card, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
    }
}
