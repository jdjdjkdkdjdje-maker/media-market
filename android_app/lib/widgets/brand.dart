// ignore: deprecated_member_use
import 'package:flutter/material.dart';

class BrandMark extends StatelessWidget {
  const BrandMark({super.key, this.size = 54, this.inverse = false});
  final double size;
  final bool inverse;
  @override
  Widget build(BuildContext context) {
    final bg = inverse ? Colors.white : const Color(0xff111111);
    final fg = inverse ? const Color(0xff111111) : Colors.white;
    return Container(
      width: size, height: size,
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(size * 0.28)),
      child: Stack(alignment: Alignment.center, children: [
        Icon(Icons.shopping_bag_outlined, color: fg, size: size * 0.64),
        Positioned(top: size * 0.39, child: Text('M', style: TextStyle(color: fg, fontSize: size * 0.21, height: 1, fontWeight: FontWeight.w800))),
        Positioned(right: size * 0.21, top: size * 0.31, child: Container(width: size * 0.09, height: size * 0.09, decoration: const BoxDecoration(color: Color(0xffd9fb65), shape: BoxShape.circle))),
      ]),
    );
  }
}

class Wordmark extends StatelessWidget {
  const Wordmark({super.key, this.light = false, this.compact = false});
  final bool light;
  final bool compact;
  @override
  Widget build(BuildContext context) => RichText(text: TextSpan(style: TextStyle(color: light ? Colors.white : const Color(0xff111111), fontFamily: 'Roboto', fontWeight: FontWeight.w800, letterSpacing: compact ? 1.1 : 2.4, fontSize: compact ? 12 : 16), children: const [TextSpan(text: 'MEDIA'), TextSpan(text: ' MARKET', style: TextStyle(fontWeight: FontWeight.w400))]));
}
