package com.whatsgooglykp.twentyonefun.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

object Brand {
    val Bg = Color(0xFF0F0C1D)
    val Card = Color(0xFF1B1633)
    val Line = Color(0xFF2F2850)
    val Red = Color(0xFFF22F46)
    val Yellow = Color(0xFFFFCC00)
    val White = Color(0xFFFFFFFF)
    val Fg = Color(0xFFF4F1FF)
    val Muted = Color(0xFFA59FC4)
    val Mint = Color(0xFF3EE0A0)
    val ScoreGreen = Color(0xFF16A34A)
}

/** True when the system "Remove animations" setting is on (animator scale 0). */
val LocalReducedMotion = staticCompositionLocalOf { false }

@Composable
fun TwentyOneFunTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = Brand.Red, onPrimary = Brand.White, secondary = Brand.Yellow, onSecondary = Brand.Bg,
            background = Brand.Bg, onBackground = Brand.Fg, surface = Brand.Card, onSurface = Brand.Fg,
            surfaceVariant = Brand.Line, onSurfaceVariant = Brand.Muted, surfaceContainer = Brand.Bg,
        ),
        content = content,
    )
}
