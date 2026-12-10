import Foundation

enum APIError: LocalizedError {
    case badURL
    case server(String)
    case network

    var errorDescription: String? {
        switch self {
        case .badURL:
            return "عنوان الخادم غير صالح. افتح الإعدادات واكتب العنوان كاملًا."
        case .server(let message):
            return message
        case .network:
            return "تعذّر الاتصال بالخادم. تحقّق من الإنترنت ثم حاول مرة أخرى."
        }
    }
}

struct APIClient {
    let base: URL

    init(base: URL) {
        let text = base.absoluteString
        self.base = text.hasSuffix("/") ? base : URL(string: text + "/") ?? base
    }

    private var decoder: JSONDecoder {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return decoder
    }

    private struct AnalyzeBody: Encodable { let url: String }
    private struct DownloadBody: Encodable {
        let url: String
        let mode: String
        let quality: String
        let items: [Int]?
    }
    private struct EmptyBody: Encodable {}

    private func endpoint(_ path: String) -> URL {
        URL(string: path, relativeTo: base) ?? base
    }

    private func send<Response: Decodable, Body: Encodable>(
        _ path: String,
        method: String,
        body: Body?
    ) async throws -> Response {
        var request = URLRequest(url: endpoint(path))
        request.httpMethod = method
        request.timeoutInterval = 60
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        if let body {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try JSONEncoder().encode(body)
        }

        do {
            let (data, response) = try await URLSession.shared.data(for: request)
            guard let http = response as? HTTPURLResponse else {
                throw APIError.network
            }
            guard (200..<300).contains(http.statusCode) else {
                throw APIError.server(Self.detail(from: data) ?? "خطأ في الخادم (\(http.statusCode)).")
            }
            if Response.self == EmptyResponse.self {
                return EmptyResponse() as! Response
            }
            return try decoder.decode(Response.self, from: data)
        } catch let error as APIError {
            throw error
        } catch {
            throw APIError.network
        }
    }

    private func get<Response: Decodable>(_ path: String) async throws -> Response {
        try await send(path, method: "GET", body: Optional<EmptyBody>.none)
    }

    private func post<Response: Decodable, Body: Encodable>(
        _ path: String,
        body: Body
    ) async throws -> Response {
        try await send(path, method: "POST", body: body)
    }

    private static func detail(from data: Data) -> String? {
        guard
            let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
            let detail = object["detail"]
        else { return nil }
        if let text = detail as? String { return text }
        return nil
    }

    // MARK: - Endpoints

    func analyze(link: String) async throws -> Analysis {
        try await post("api/analyze", body: AnalyzeBody(url: link))
    }

    func startDownload(
        analysis: Analysis,
        mode: String,
        quality: QualityOption,
        items: [Int]?
    ) async throws -> Job {
        try await post(
            "api/download",
            body: DownloadBody(
                url: analysis.url,
                mode: mode,
                quality: quality.key,
                items: items
            )
        )
    }

    func job(id: String) async throws -> Job {
        try await get("api/jobs/\(id)")
    }

    func cancel(id: String) async throws {
        let _: EmptyResponse = try await post("api/jobs/\(id)/cancel", body: EmptyBody())
    }

    func fileURL(for job: Job) -> URL? {
        guard let path = job.fileUrl else { return nil }
        return endpoint(path)
    }
}
