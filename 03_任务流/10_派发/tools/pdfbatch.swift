import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

// 用法：swift pdfbatch.swift <pdf> <scale> <outdir> < spec.csv
// spec.csv 每行：序号,页号(1基),x,y,w,h   （x/y/w/h 单位 pt，y 从上算）
let args = CommandLine.arguments
guard args.count >= 4 else { print("usage: pdfbatch <pdf> <scale> <outdir> < spec"); exit(1) }
let pdfURL = URL(fileURLWithPath: args[1])
let scale = CGFloat(Double(args[2])!)
let outDir = args[3]
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
guard let doc = CGPDFDocument(pdfURL as CFURL) else { print("no pdf"); exit(1) }

let data = FileHandle.standardInput.readDataToEndOfFile()
let text = String(data: data, encoding: .utf8) ?? ""
var count = 0
for line in text.split(separator: "\n") {
    let f = line.split(separator: ",").map { String($0).trimmingCharacters(in: .whitespaces) }
    guard f.count >= 6, let pageNo = Int(f[1]) else { continue }
    let x = CGFloat(Double(f[2])!), y = CGFloat(Double(f[3])!)
    let w = CGFloat(Double(f[4])!), h = CGFloat(Double(f[5])!)
    guard let page = doc.page(at: pageNo) else { continue }
    let W = Int(w * scale), H = Int(h * scale)
    guard let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceGray(),
                              bitmapInfo: CGImageAlphaInfo.none.rawValue) else { continue }
    ctx.setFillColor(CGColor(gray: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
    ctx.scaleBy(x: scale, y: scale)
    let fullH = page.getBoxRect(.mediaBox).height
    ctx.translateBy(x: -x, y: h - (fullH - y))
    ctx.drawPDFPage(page)
    guard let img = ctx.makeImage() else { continue }
    let out = URL(fileURLWithPath: outDir).appendingPathComponent("\(f[0]).jpg")
    guard let dest = CGImageDestinationCreateWithURL(out as CFURL, UTType.jpeg.identifier as CFString, 1, nil) else { continue }
    CGImageDestinationAddImage(dest, img, [kCGImageDestinationLossyCompressionQuality: 0.85] as CFDictionary)
    if CGImageDestinationFinalize(dest) { count += 1 }
}
print("wrote \(count) images")
