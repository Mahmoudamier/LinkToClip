import Foundation

/// One genuinely available quality choice returned by the API.
struct QualityOption: Codable, Identifiable, Hashable {
    let key: String
    let label: String
    let detail: String
    let size: Int?
    let sizeLabel: String
    let ext: String
    let best: Bool
    let needsFfmpeg: Bool

    var id: String { key }

    var sizeText: String {
        if !sizeLabel.isEmpty { return sizeLabel }
        guard let size, size > 0 else { return "" }
        return ByteCountFormatter.string(fromByteCount: Int64(size), countStyle: .file)
    }
}

struct PlaylistItem: Codable, Identifiable, Hashable {
    let index: Int
    let title: String
    let url: String
    let duration: Int?
    let durationLabel: String
    let thumbnail: String?

    var id: Int { index }
}

struct Playlist: Codable, Hashable {
    let title: String
    let url: String
    let thumbnail: String?
    let count: Int
    let items: [PlaylistItem]
}

struct Analysis: Codable, Hashable {
    let url: String
    let platform: String
    let platformName: String
    let title: String
    let thumbnail: String?
    let duration: Int?
    let durationLabel: String
    let mediaKind: String
    let video: [QualityOption]
    let audio: [QualityOption]
    let playlist: Playlist?
    let notes: [String]
}

struct Job: Codable, Identifiable, Hashable {
    let id: String
    let status: String
    let stage: String
    let progress: Double
    let downloadedBytes: Int
    let totalBytes: Int
    let speed: Double
    let eta: Int?
    let title: String
    let platform: String
    let thumbnail: String
    let filename: String
    let size: Int
    let error: String
    let fileUrl: String?

    var isActive: Bool {
        ["queued", "analyzing", "downloading", "packaging"].contains(status)
    }

    var isFinished: Bool {
        ["done", "failed", "cancelled"].contains(status)
    }
}

struct EmptyResponse: Codable {}
