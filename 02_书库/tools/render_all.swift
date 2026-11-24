import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
guard args.count >= 4 else { print("usage: render_all <pdf> <scale> <outdir> [start] [end]"); exit(1) }
let pdfURL = URL(fileURLWithPath: args[1]) as CFURL
let scale = CGFloat(Double(args[2])!)
let outdir = args[3]
let start = args.count > 4 ? Int(args[4])! : 1
let end = args.count > 5 ? Int(args[5])! : 100000
try? FileManager.default.createDirectory(atPath: outdir, withIntermediateDirectories: true, attributes: nil)

guard let doc = CGPDFDocument(pdfURL) else { print("no pdf"); exit(1) }
let n = doc.numberOfPages
let last = min(end, n)
for p in start...last {
    let out = "\(outdir)/p\(p).png"
    if FileManager.default.fileExists(atPath: out) { continue }
    guard let page = doc.page(at: p) else { continue }
    let rect = page.getBoxRect(.mediaBox)
    let W = Int(rect.width * scale), H = Int(rect.height * scale)
    guard let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue) else { continue }
    ctx.setFillColor(CGColor(gray: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
    ctx.scaleBy(x: scale, y: scale)
    ctx.drawPDFPage(page)
    guard let img = ctx.makeImage() else { continue }
    let url = URL(fileURLWithPath: out) as CFURL
    guard let dest = CGImageDestinationCreateWithURL(url, UTType.png.identifier as CFString, 1, nil) else { continue }
    CGImageDestinationAddImage(dest, img, nil)
    CGImageDestinationFinalize(dest)
}
print("rendered \(start)...\(last)")
