// Renders one PDF page to PNG (for looking at tables the text extraction garbles). macOS PDFKit, no dependencies.
// usage: pdfpage file.pdf PAGE out.png [scale]
import AppKit
import PDFKit
let a = CommandLine.arguments
guard a.count >= 4, let doc = PDFDocument(url: URL(fileURLWithPath: a[1])), let n = Int(a[2]), let page = doc.page(at: n - 1) else {
    FileHandle.standardError.write("usage: pdfpage file.pdf PAGE out.png [scale]\n".data(using: .utf8)!); exit(1)
}
let scale = a.count > 4 ? CGFloat(Double(a[4]) ?? 2) : 2
let box = page.bounds(for: .mediaBox)
let size = NSSize(width: box.width * scale, height: box.height * scale)
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size.width), pixelsHigh: Int(size.height), bitsPerSample: 8,
                           samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
let ctx = NSGraphicsContext(bitmapImageRep: rep)!
NSGraphicsContext.current = ctx
ctx.cgContext.setFillColor(NSColor.white.cgColor)
ctx.cgContext.fill(CGRect(origin: .zero, size: size))
ctx.cgContext.scaleBy(x: scale, y: scale)
page.draw(with: .mediaBox, to: ctx.cgContext)
NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[3]))
