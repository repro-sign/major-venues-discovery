// Prints the text of a PDF, one "=== page N ===" header per page. macOS PDFKit, no dependencies.
import Foundation
import PDFKit
guard CommandLine.arguments.count == 2, let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else {
    FileHandle.standardError.write("usage: pdftext file.pdf (or unreadable PDF)\n".data(using: .utf8)!); exit(1)
}
for i in 0..<doc.pageCount { print("=== page \(i + 1) ===\n" + (doc.page(at: i)?.string ?? "")) }
