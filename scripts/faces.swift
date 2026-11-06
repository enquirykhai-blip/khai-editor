// Largest face per image with macOS Vision. Usage: swift faces.swift a.png b.png ...
// Prints one line per image: "<path>\t<top>\t<bottom>\t<left>\t<right>" in pixels from the top-left, or "<path>\t-" when no face.
import Foundation
import Vision
import AppKit

for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("\(path)\t-"); continue }
    let req = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    let w = Double(cg.width), h = Double(cg.height)
    guard let f = (req.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width }) else { print("\(path)\t-"); continue }
    let b = f.boundingBox  // normalised, origin bottom-left
    print(String(format: "%@\t%.0f\t%.0f\t%.0f\t%.0f", path, (1 - b.maxY) * h, (1 - b.minY) * h, b.minX * w, b.maxX * w))
}
