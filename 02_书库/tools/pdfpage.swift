import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
guard args.count >= 5 else { print("usage: pdfpage <pdf> <page1based> <scale> <out.png> [cx cy cw ch]  (crop in points, cy from top)"); exit(1) }
let pdfURL = URL(fileURLWithPath: args[1])
let pageNo = Int(args[2])!
let scale = CGFloat(Double(args[3])!)
let out = args[4]

guard let doc = CGPDFDocument(pdfURL as CFURL) else { print("no pdf"); exit(1) }
guard let page = doc.page(at: pageNo) else { print("no page"); exit(1) }
let rect = page.getBoxRect(.mediaBox)
let fullW = rect.width, fullH = rect.height

var cx: CGFloat = 0, cy: CGFloat = 0, cw = fullW, ch = fullH
if args.count >= 9 {
    cx = CGFloat(Double(args[5])!)
    cy = CGFloat(Double(args[6])!)
    cw = CGFloat(Double(args[7])!)
    ch = CGFloat(Double(args[8])!)
}
let W = Int(cw * scale), H = Int(ch * scale)
guard let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0,
                          space: CGColorSpaceCreateDeviceGray(),
                          bitmapInfo: CGImageAlphaInfo.none.rawValue) else { print("no ctx"); exit(1) }
ctx.setFillColor(CGColor(gray: 1, alpha: 1))
ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
ctx.scaleBy(x: scale, y: scale)
ctx.translateBy(x: -cx, y: ch - (fullH - cy))
ctx.drawPDFPage(page)
guard let img = ctx.makeImage() else { print("no img"); exit(1) }
let outURL = URL(fileURLWithPath: out)
guard let dest = CGImageDestinationCreateWithURL(outURL as CFURL, UTType.png.identifier as CFString, 1, nil) else { print("no dest"); exit(1) }
CGImageDestinationAddImage(dest, img, nil)
CGImageDestinationFinalize(dest)
print("wrote \(out) \(W)x\(H)")
