<template>
  <div class="twin-stage" :class="{ 'is-night': isNight }">
    <div class="twin-atmosphere" :style="atmosphereStyle" aria-hidden="true"></div>
    <div class="twin-grid-floor" aria-hidden="true"></div>
    <div class="twin-scanline" aria-hidden="true"></div>

    <!-- Top Glassmorphic Telemetry HUD (Enlarged Typography) -->
    <div class="twin-hud-top">
      <span class="hud-chip">
        <i class="hud-dot" :class="netGridStatus.cls"></i>
        {{ netGridStatus.label }}
      </span>
      <span class="hud-chip">
        24/7 绿电匹配 <b>{{ fmt(greenSharePct, 0) }}%</b>
      </span>
      <span class="hud-chip">
        分时电价 <b :class="{ 'text-amber': isPeakPrice }">{{ fmt(snapshot.price_cny_kwh, 2) }}</b> 元/kWh
      </span>
      <span class="hud-chip">
        BMS 估算温升 <b>{{ fmt(bmsHealth?.est_peak_temp_c || 27.5, 1) }}°C</b>
      </span>
      <span class="hud-chip">
        瞬时碳排 <b>{{ fmt((snapshot.scope1_kg || 0) + (snapshot.scope2_kg || 0), 0) }}</b> kgCO₂/h
      </span>
      <span v-if="weatherRegime" class="hud-chip weather-chip">
        {{ weatherBadge }}
      </span>
      <span v-if="activeShadow" class="hud-chip shadow-chip">
        ⚡ 影子策略生效中 ({{ activeShadow.sop?.shadow_patch?.cost_delta_pct }}% 成本)
      </span>
    </div>

    <svg viewBox="0 0 960 475" class="twin-svg" role="img" aria-label="青屿零碳园区 2.5D 源网荷储与多能耦合数字孪生">
      <defs>
        <filter id="glow-emerald" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="3.8" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <filter id="glow-amber" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="4.2" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <filter id="glow-cyan" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="3.8" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <linearGradient id="tower-front" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#357d6a" />
          <stop offset="100%" stop-color="#0c241e" />
        </linearGradient>
        <linearGradient id="tower-side" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1e4e42" />
          <stop offset="100%" stop-color="#071814" />
        </linearGradient>
        <linearGradient id="aidc-front" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#276d80" />
          <stop offset="100%" stop-color="#0a212b" />
        </linearGradient>
        <linearGradient id="bess-front" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1f584a" />
          <stop offset="100%" stop-color="#0a201b" />
        </linearGradient>
        <linearGradient id="pv-glass" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" :stop-color="pvPower > 50 ? '#86ffc4' : '#254c44'" />
          <stop offset="50%" :stop-color="pvPower > 50 ? '#2fa07c' : '#173730'" />
          <stop offset="100%" :stop-color="pvPower > 50 ? '#145544' : '#0e231e'" />
        </linearGradient>
        <linearGradient id="soc-liquid" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0%" :stop-color="socColor" stop-opacity="0.96" />
          <stop offset="100%" stop-color="#dcffe6" stop-opacity="0.98" />
        </linearGradient>
        <radialGradient id="core-halo" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#6ef3b8" stop-opacity="0.34" />
          <stop offset="60%" stop-color="#2ca880" stop-opacity="0.09" />
          <stop offset="100%" stop-color="#2ca880" stop-opacity="0" />
        </radialGradient>
      </defs>

      <!-- Night Starfield -->
      <g v-if="isNight" class="starfield">
        <circle v-for="(st, idx) in stars" :key="idx" :cx="st.x" :cy="st.y" :r="st.r" fill="#d2ecff" :style="{ animationDelay: st.delay }" class="star-twinkle" />
      </g>

      <!-- Environmental Weather Atmosphere Layer (Secondary Context) -->
      <g v-if="weatherRegime === 'cloudy' || weatherRegime === 'rainy'" class="weather-clouds" opacity="0.52">
        <g class="cloud-drift-1">
          <ellipse cx="220" cy="48" rx="48" ry="14" fill="#7aa6b8" />
          <ellipse cx="246" cy="42" rx="34" ry="12" fill="#9bc2d1" />
        </g>
        <g class="cloud-drift-2">
          <ellipse cx="690" cy="54" rx="54" ry="15" fill="#6d99ab" />
          <ellipse cx="720" cy="48" rx="36" ry="12" fill="#8cb5c6" />
        </g>
      </g>
      <g v-if="weatherRegime === 'rainy'" class="weather-rain">
        <line v-for="rx in [140,215,295,380,465,555,645,735,820]" :key="rx" :x1="rx" y1="62" :x2="rx - 14" y2="116" stroke="#78d6f5" stroke-width="1.2" stroke-dasharray="6 10" opacity="0.52" class="rain-streak" />
      </g>
      <g v-if="weatherRegime === 'gale'" class="weather-gale">
        <path v-for="(gy, gi) in [64, 96, 134]" :key="gy" :d="`M 60 ${gy} Q 290 ${gy - 12} 490 ${gy} T 900 ${gy}`" fill="none" stroke="#8ff7e6" stroke-width="1.3" stroke-dasharray="28 40" opacity="0.45" :style="{ animationDelay: gi * 0.4 + 's' }" class="wind-gust" />
      </g>
      <rect v-if="weatherRegime === 'heatwave'" x="0" y="0" width="960" height="475" fill="rgba(255, 138, 60, 0.055)" class="heat-shimmer" pointer-events="none" />

      <!-- Celestial Sun / Moon Orbital Arc -->
      <path d="M 110 74 Q 480 -18 850 74" fill="none" stroke="#4d8572" stroke-opacity="0.26" stroke-dasharray="4 6" />
      <g :transform="`translate(${celestialPos.x}, ${celestialPos.y})`" class="celestial-body">
        <g v-if="!isNight" class="sun-rays">
          <line v-for="ang in [0,45,90,135,180,225,270,315]" :key="ang" x1="0" y1="-17" x2="0" y2="-24" stroke="#ffe18c" stroke-width="1.6" stroke-linecap="round" :transform="`rotate(${ang})`" opacity="0.68" />
        </g>
        <circle :r="isNight ? 9.5 : 12.5" :fill="isNight ? '#bfe0ff' : '#ffdd82'" :filter="isNight ? 'url(#glow-cyan)' : 'url(#glow-amber)'" opacity="0.95" />
        <circle v-if="isNight" cx="4" cy="-2" r="7.5" fill="#0d2028" />
        <circle v-if="!isNight" r="26" fill="#ffd97d" opacity="0.12" />
      </g>

      <!-- Isometric Industrial Campus Platform + 10kV Microgrid Ring Busbar -->
      <polygon points="480,104 785,222 480,342 175,222" fill="#0b1f1a" stroke="#245243" stroke-width="1.1" opacity="0.9" />
      <polygon points="480,126 700,214 480,302 260,214" fill="#0f2922" stroke="#366e5b" stroke-width="1.2" opacity="0.95" />
      <polygon points="480,144 662,218 480,290 298,218" fill="url(#core-halo)" />
      <!-- Subtle perspective campus road lines -->
      <line x1="260" y1="214" x2="700" y2="214" stroke="#285848" stroke-width="0.8" stroke-dasharray="4 6" opacity="0.45" />
      <line x1="480" y1="126" x2="480" y2="302" stroke="#285848" stroke-width="0.8" stroke-dasharray="4 6" opacity="0.45" />
      <!-- 10kV Microgrid Illuminated Ring Busbar -->
      <ellipse cx="480" cy="218" rx="164" ry="62" fill="none" stroke="#6ef0be" stroke-width="1.2" stroke-opacity="0.32" stroke-dasharray="10 6" class="busbar-flow" />
      <ellipse cx="480" cy="218" rx="146" ry="54" fill="none" stroke="#5ee0f5" stroke-width="0.9" stroke-opacity="0.22" class="radar-wave" />

      <!-- ============ 10 MULTI-PHYSICS ENERGY, HEAT, H2 & WATER CONDUITS ============ -->
      <g v-for="flow in flows" :key="flow.id" class="flow-group">
        <!-- Base insulated pipe / cable trench -->
        <path :d="flow.d" fill="none" stroke="#16322b" :stroke-width="flow.dashed ? 3.2 : 4.6" stroke-linecap="round" />
        <!-- Active glowing flow stream -->
        <path
          v-if="flow.power > 1"
          :d="flow.d"
          fill="none"
          :stroke="flow.color"
          :stroke-width="flow.width"
          stroke-linecap="round"
          stroke-opacity="0.78"
          :stroke-dasharray="flow.dashed ? '7 5' : undefined"
          :filter="flow.filter"
          :class="flow.dashed ? 'dash-march' : 'active-conduit'"
        />
        <!-- Animated energy / fluid packets -->
        <template v-if="flow.power > 1">
          <circle v-for="idx in flow.particles" :key="flow.id + '-' + idx" :r="flow.radius" :fill="flow.particleColor" :filter="flow.filter">
            <animateMotion
              :path="flow.d"
              :dur="flow.dur + 's'"
              :begin="((idx - 1) * (flow.dur / flow.particles)).toFixed(2) + 's'"
              repeatCount="indefinite"
            />
          </circle>
        </template>
        <!-- High-readability flow pill badge -->
        <g v-if="flow.power > 1 && flow.badge" :transform="`translate(${flow.badge.x}, ${flow.badge.y})`">
          <rect x="-46" y="-11" width="92" height="22" rx="11" fill="#081915ee" :stroke="flow.color" stroke-width="1" stroke-opacity="0.78" />
          <text text-anchor="middle" y="3.5" :fill="flow.particleColor" font-size="10" font-weight="600" font-family="monospace">{{ flow.badge.text }}</text>
        </g>
      </g>

      <!-- ============ ZONE 1: DISTRIBUTED SOLAR PV ARRAY + DC/AC INVERTER (Top-Left) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'solar' }" transform="translate(148, 122)" tabindex="0" role="button" aria-label="光伏发电阵列" @click="selectZone('solar')" @keydown.enter="selectZone('solar')">
        <ellipse cx="0" cy="24" rx="68" ry="23" fill="#0b201a" stroke="#2f6653" stroke-width="1.1" />
        <!-- 2x4 Detailed Solar Silicon Panel Matrix with Mounting Frames & Shadows -->
        <g v-for="(panel, pi) in pvPanels" :key="pi" :transform="`translate(${panel.x}, ${panel.y})`">
          <!-- Shadow -->
          <polygon points="-13,8 11,2 18,12 -6,18" fill="#05110e" opacity="0.55" />
          <!-- Support struts -->
          <line x1="-8" y1="6" x2="-8" y2="12" stroke="#5b8d7c" stroke-width="1.2" />
          <line x1="8" y1="1" x2="8" y2="7" stroke="#5b8d7c" stroke-width="1.2" />
          <!-- Silicon Panel Glass -->
          <polygon points="-15,-4 10,-11 19,2 -6,9" fill="url(#pv-glass)" :stroke="pvPower > 50 ? '#9affc8' : '#3d6b5c'" stroke-width="1" />
          <!-- Micro cell grid -->
          <line x1="-2.5" y1="-7.5" x2="6.5" y2="5.5" stroke="#ffffff35" stroke-width="0.7" />
          <line x1="-10.5" y1="-1" x2="14.5" y2="-8" stroke="#ffffff2a" stroke-width="0.7" />
          <line x1="-8" y1="4" x2="17" y2="-3" stroke="#ffffff24" stroke-width="0.7" />
          <!-- Solar glint shimmer -->
          <polygon v-if="pvPower > 180" points="-13,-3 9,-9 16,1 -5,7" fill="#d4ffe8" opacity="0.22" class="pv-shimmer" :style="{ animationDelay: (pi * 0.35) + 's' }" />
        </g>
        <!-- String Inverter Box (DC -> AC) -->
        <g transform="translate(50, 14)">
          <polygon points="-10,-8 0,-12 10,-8 0,-4" fill="#3a7a67" stroke="#85f5c2" stroke-width="0.8" />
          <polygon points="-10,-8 0,-4 0,8 -10,4" fill="#13342c" stroke="#366c5b" stroke-width="0.8" />
          <polygon points="0,-4 10,-8 10,4 0,8" fill="#0d2620" stroke="#2c594b" stroke-width="0.8" />
          <circle cx="-5" cy="1" r="1.8" :fill="pvPower > 50 ? '#7ef5be' : '#4a685e'" class="led-blink" />
          <text x="0" y="18" text-anchor="middle" fill="#82bda8" font-size="8" font-family="monospace">逆变器</text>
        </g>

        <g transform="translate(0, -48)" class="node-tag">
          <rect x="-86" y="-25" width="172" height="50" rx="10" fill="#091d18f0" :stroke="activeZone === 'solar' ? '#95f9c3' : '#316a57'" stroke-width="1.2" />
          <text x="-72" y="-6" fill="#95cbb6" font-size="11" font-weight="600" letter-spacing="0.6">SOLAR · 5MWp 光伏阵</text>
          <text x="-72" y="16" fill="#f0fff6" font-size="18" font-family="monospace" font-weight="700">{{ fmt(pvPower, 0) }}<tspan font-size="11" fill="#96cab4"> kW</tspan></text>
          <circle cx="72" cy="-9" r="4" :fill="pvPower > 50 ? '#8ef5b3' : '#4a685e'" />
        </g>
      </g>

      <!-- ============ ZONE 2: WIND TURBINE MATRIX + STEP-UP TRANSFORMER (Mid-Left) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'wind' }" transform="translate(114, 266)" tabindex="0" role="button" aria-label="分散式风电矩阵" @click="selectZone('wind')" @keydown.enter="selectZone('wind')">
        <ellipse cx="0" cy="24" rx="60" ry="20" fill="#0b201a" stroke="#2f6653" stroke-width="1.1" />
        <!-- Aerodynamic wind wake streamlines -->
        <g v-if="windPower > 60" stroke="#76f5ea" stroke-width="1.1" stroke-linecap="round" opacity="0.52" class="wind-streams">
          <path d="M -62 -24 Q -38 -28 -18 -22" fill="none" stroke-dasharray="12 10" class="dash-march" />
          <path d="M -66 -6 Q -42 -10 -20 -4" fill="none" stroke-dasharray="14 10" class="dash-march" />
          <path d="M -56 10 Q -32 6 -12 12" fill="none" stroke-dasharray="10 12" class="dash-march" />
        </g>
        <!-- 3 Perspective Wind Turbines (Back, Left-Front, Right-Front) -->
        <g v-for="(tb, ti) in turbines" :key="ti" :transform="`translate(${tb.x}, ${tb.y}) scale(${tb.s})`">
          <ellipse cx="4" cy="22" rx="9" ry="3" fill="#05110e" opacity="0.6" />
          <!-- Tapered Tower -->
          <polygon points="-2.6,21 2.6,21 1.3,-25 -1.3,-25" fill="#a8dbd0" />
          <!-- Nacelle + Aviation Red Blinker -->
          <rect x="-4.5" y="-27.5" width="9" height="4.5" rx="2" fill="#d8fff6" />
          <circle cx="3.5" cy="-29" r="1.4" fill="#ff7b72" class="led-blink" :style="{ animationDelay: ti * 0.4 + 's' }" />
          <!-- Aerodynamic 3-Blade Rotor -->
          <g transform="translate(-1, -25.5)">
            <g class="turbine-rotor" :style="{ animationDuration: turbineDuration, animationDelay: (-ti * 0.7) + 's' }">
              <path d="M 0 0 C -2.8 -8 -2.2 -16 0 -22 C 2.4 -15 2.2 -7 0 0 Z" fill="#e0fff8" />
              <path d="M 0 0 C 8 2 15 6.5 19.5 11.5 C 12.5 11.5 5.5 7 0 0 Z" fill="#a5f2e4" />
              <path d="M 0 0 C -6 6 -12.5 10.5 -19 11.5 C -15 5.5 -8.5 1.5 0 0 Z" fill="#78e5d8" />
            </g>
            <circle r="3" fill="#f0fffa" />
          </g>
        </g>
        <!-- Pad-mounted Step-up Transformer -->
        <g transform="translate(46, 16)">
          <rect x="-8" y="-6" width="16" height="12" rx="2" fill="#17443d" stroke="#6ef2e6" stroke-width="0.9" />
          <line x1="-5" y1="-2" x2="5" y2="-2" stroke="#85fff2" stroke-width="0.8" />
          <line x1="-5" y1="2" x2="5" y2="2" stroke="#85fff2" stroke-width="0.8" />
        </g>
        <g transform="translate(8, 66)" class="node-tag">
          <rect x="-86" y="-23" width="172" height="48" rx="10" fill="#091d18f0" :stroke="activeZone === 'wind' ? '#70f0e8' : '#316a57'" stroke-width="1.2" />
          <text x="-72" y="-5" fill="#92ccc6" font-size="11" font-weight="600" letter-spacing="0.6">WIND · 3MW 永磁风电</text>
          <text x="-72" y="16" fill="#ebfffe" font-size="18" font-family="monospace" font-weight="700">{{ fmt(windPower, 0) }}<tspan font-size="11" fill="#8cc9c5"> kW</tspan></text>
          <circle cx="72" cy="-8" r="4" :fill="windPower > 10 ? '#6ef2e6' : '#4a685e'" />
        </g>
      </g>

      <!-- ============ ZONE 3: LIQUID-COOLED BESS CONTAINERS + PCS (Bottom-Left-Center) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'storage' }" transform="translate(306, 358)" tabindex="0" role="button" aria-label="构网型共享储能电站" @click="selectZone('storage')" @keydown.enter="selectZone('storage')">
        <ellipse cx="0" cy="18" rx="68" ry="20" fill="#0b201a" stroke="#2f6653" stroke-width="1.1" />
        <!-- Back BESS Container #2 -->
        <g transform="translate(18, -12)">
          <polygon points="-24,-14 4,-24 28,-14 0,-4" fill="#3b7866" stroke="#75dfb9" stroke-width="0.85" />
          <polygon points="-24,-14 0,-4 0,16 -24,6" fill="url(#bess-front)" stroke="#397262" stroke-width="0.85" />
          <polygon points="0,-4 28,-14 28,6 0,16" fill="#0c241e" stroke="#2f5d50" stroke-width="0.85" />
          <!-- Roof cooling fan -->
          <ellipse cx="2" cy="-14" rx="6" ry="2.6" fill="#0c2620" stroke="#75e5be" stroke-width="0.7" />
        </g>
        <!-- Front BESS Container #1 with Live Liquid SOC Meter & Cooling Louvers -->
        <g transform="translate(-14, 2)">
          <polygon points="-28,-16 4,-28 30,-16 -2,-4" fill="#478d78" stroke="#8ff5c6" stroke-width="0.95" />
          <polygon points="-28,-16 -2,-4 -2,18 -28,6" fill="url(#bess-front)" stroke="#448573" stroke-width="0.95" />
          <polygon points="-2,-4 30,-16 30,6 -2,18" fill="#0f2b24" stroke="#35685a" stroke-width="0.95" />
          <!-- Live Animated SOC Liquid Gauge -->
          <rect x="-22" :y="10 - socFillPx" width="14" :height="socFillPx" rx="2.5" fill="url(#soc-liquid)" filter="url(#glow-emerald)" class="soc-bar-anim" />
          <rect x="-22" y="-12" width="14" height="22" rx="2.5" fill="none" stroke="#a6f2d8" stroke-width="1" />
          <!-- Cooling Louvers on side face -->
          <line x1="6" y1="-2" x2="22" y2="-8" stroke="#4f9b86" stroke-width="1.2" />
          <line x1="6" y1="3" x2="22" y2="-3" stroke="#4f9b86" stroke-width="1.2" />
          <line x1="6" y1="8" x2="22" y2="2" stroke="#4f9b86" stroke-width="1.2" />
          <text x="14" y="-10" text-anchor="middle" fill="#e6fff0" font-size="9" font-family="monospace" font-weight="700">{{ fmt(socPct, 0) }}%</text>
        </g>
        <!-- PCS Inverter Skid -->
        <g transform="translate(48, 8)">
          <rect x="-9" y="-8" width="18" height="14" rx="2.5" fill="#184a40" stroke="#8ff5ba" stroke-width="0.9" />
          <text x="0" y="1" text-anchor="middle" fill="#d8ffea" font-size="6.8" font-family="monospace" font-weight="700">PCS</text>
        </g>

        <g transform="translate(4, 54)" class="node-tag">
          <rect x="-102" y="-23" width="204" height="48" rx="10" fill="#091d18f0" :stroke="activeZone === 'storage' ? '#a5f58a' : '#316a57'" stroke-width="1.2" />
          <text x="-88" y="-5" fill="#9bc7a8" font-size="11" font-weight="600" letter-spacing="0.6">BESS · 构网储能 {{ storageStateLabel }}</text>
          <text x="-88" y="16" fill="#f0ffe6" font-size="16" font-family="monospace" font-weight="700">
            {{ storageNet >= 0 ? '+' : '' }}{{ fmt(storageNet, 0) }}<tspan font-size="10.5" fill="#9ac49a"> kW</tspan>
            <tspan dx="8" font-size="12" :fill="socColor">SOC {{ fmt(socPct, 1) }}%</tspan>
          </text>
        </g>
      </g>

      <!-- ============ ZONE 4: 110kV DOUBLE-CIRCUIT GRID TOWER + MAIN TRANSFORMER + SOP (Top-Right) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'grid' }" transform="translate(806, 122)" tabindex="0" role="button" aria-label="110kV主网联络与SOP柔性互联" @click="selectZone('grid')" @keydown.enter="selectZone('grid')">
        <ellipse cx="0" cy="26" rx="68" ry="22" fill="#0b201a" stroke="#2f6653" stroke-width="1.1" />
        <!-- Detailed 110kV Lattice Steel Tower -->
        <g transform="translate(18, 2)">
          <path d="M -18 22 L -5 -28 L 5 -28 L 18 22 M -13 6 L 13 6 M -9 -10 L 9 -10 M -22 -12 L 22 -12 M -16 -22 L 16 -22" fill="none" :stroke="gridNet > 0 ? '#f6c478' : '#7cf0be'" stroke-width="1.8" stroke-linecap="round" />
          <!-- Cross bracing -->
          <path d="M -12 18 L 8 6 M 12 18 L -8 6 M -8 4 L 6 -10 M 8 4 L -6 -10" fill="none" :stroke="gridNet > 0 ? '#f6c47899' : '#7cf0be99'" stroke-width="1" />
          <!-- Insulator strings -->
          <line x1="-22" y1="-12" x2="-22" y2="-6" stroke="#fff0cc" stroke-width="2" />
          <line x1="22" y1="-12" x2="22" y2="-6" stroke="#fff0cc" stroke-width="2" />
          <circle cx="0" cy="-31" r="4.5" :fill="gridNet > 0 ? '#ffd58a' : '#8affcb'" :filter="gridNet > 0 ? 'url(#glow-amber)' : 'url(#glow-emerald)'" class="beacon-pulse" />
        </g>
        <!-- 110kV/10kV Main Substation Transformer + SOP Converter -->
        <g transform="translate(-32, 16)">
          <polygon points="-16,-8 0,-15 16,-8 0,-1" fill="#5e5236" stroke="#f5cb82" stroke-width="0.9" />
          <polygon points="-16,-8 0,-1 0,12 -16,5" fill="#2d2617" stroke="#b38d50" stroke-width="0.8" />
          <polygon points="0,-1 16,-8 16,5 0,12" fill="#1e1910" stroke="#85693b" stroke-width="0.8" />
          <!-- Bushings -->
          <line x1="-6" y1="-11" x2="-6" y2="-19" stroke="#ffe4ab" stroke-width="1.8" />
          <line x1="0" y1="-13" x2="0" y2="-21" stroke="#ffe4ab" stroke-width="1.8" />
          <line x1="6" y1="-11" x2="6" y2="-19" stroke="#ffe4ab" stroke-width="1.8" />
          <text x="0" y="22" text-anchor="middle" fill="#e8c98e" font-size="8.5" font-family="monospace">主变·SOP</text>
        </g>

        <g transform="translate(0, -48)" class="node-tag">
          <rect x="-92" y="-25" width="184" height="50" rx="10" fill="#091d18f0" :stroke="activeZone === 'grid' ? '#f4c078' : '#316a57'" stroke-width="1.2" />
          <text x="-78" y="-6" fill="#d1b890" font-size="11" font-weight="600" letter-spacing="0.6">GRID · {{ gridNet >= 0 ? '110kV 市电购入' : '绿电余电上网' }}</text>
          <text x="-78" y="16" :fill="gridNet >= 0 ? '#ffecd0' : '#ccffe9'" font-size="18" font-family="monospace" font-weight="700">{{ fmt(Math.abs(gridNet), 0) }}<tspan font-size="11" fill="#a8bfb3"> kW</tspan></text>
          <circle cx="78" cy="-9" r="4" :fill="gridNet > gridLimit * 0.8 ? '#ff8b72' : gridNet > 0 ? '#f4c078' : '#7cf0be'" />
        </g>
      </g>

      <!-- ============ ZONE 5: ZERO-CARBON CAMPUS CORE + SMART MFG + 10kV SWITCHGEAR (Center) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'load' }" transform="translate(480, 212)" tabindex="0" role="button" aria-label="青屿零碳制造与微网核心中枢" @click="selectZone('load')" @keydown.enter="selectZone('load')">
        <!-- Left Precision Manufacturing Plant with Sawtooth Skylights & Roof PV Strip -->
        <polygon points="-132,-18 -72,-46 -32,-28 -92,0" fill="#4a8d73" stroke="#85e6be" stroke-width="0.8" />
        <polygon points="-132,-18 -92,0 -92,48 -132,30" fill="url(#tower-front)" stroke="#34705c" stroke-width="0.8" />
        <polygon points="-92,0 -32,-28 -32,20 -92,48" fill="url(#tower-side)" stroke="#245243" stroke-width="0.8" />
        <!-- Plant skylight ridges & glowing production line bar -->
        <line x1="-118" y1="-16" x2="-74" y2="-36" stroke="#b6ffd9" stroke-width="1.4" opacity="0.6" />
        <line x1="-102" y1="-9" x2="-58" y2="-29" stroke="#b6ffd9" stroke-width="1.4" opacity="0.6" />
        <path d="M -122 14 L -100 24 M -122 25 L -100 35" stroke="#88f7c4" stroke-width="2.2" stroke-linecap="round" opacity="0.82" />

        <!-- Central Zero-Carbon Command Tower -->
        <polygon points="-50,-78 0,-102 50,-78 0,-54" fill="#68ba95" stroke="#b2f7d4" stroke-width="1" />
        <polygon points="-50,-78 0,-54 0,38 -50,14" fill="url(#tower-front)" stroke="#448e74" stroke-width="0.8" />
        <polygon points="0,-54 50,-78 50,14 0,38" fill="url(#tower-side)" stroke="#2f6654" stroke-width="0.8" />
        <!-- Roof HVAC/Solar Crown & Communication Spire -->
        <polygon points="-24,-80 0,-91 24,-80 0,-69" fill="#1e5244" stroke="#9ef7cc" stroke-width="0.8" />
        <!-- Multi-floor Glass Facade Glow -->
        <g :stroke="loadGlowColor" stroke-width="2.8" stroke-linecap="round" opacity="0.88">
          <path d="M -38 -54 L -10 -41 M -38 -38 L -10 -25 M -38 -22 L -10 -9 M -38 -6 L -10 7 M -38 10 L -10 23" />
          <path d="M 10 -41 L 38 -54 M 10 -25 L 38 -38 M 10 -9 L 38 -22 M 10 7 L 38 -6" opacity="0.7" />
        </g>

        <!-- Right R&D + 10kV Switchgear Wing -->
        <polygon points="52,-26 98,-46 134,-29 88,-9" fill="#529174" stroke="#8ee3bc" stroke-width="0.8" />
        <polygon points="52,-26 88,-9 88,40 52,23" fill="url(#tower-front)" stroke="#34705c" stroke-width="0.8" />
        <polygon points="88,-9 134,-29 134,20 88,40" fill="url(#tower-side)" stroke="#245243" stroke-width="0.8" />
        <path d="M 60 -6 L 80 3 M 60 6 L 80 15 M 98 2 L 122 -9" stroke="#76f5e8" stroke-width="2" stroke-linecap="round" opacity="0.72" />

        <!-- Core 10kV Microgrid Balance Pulse Node -->
        <ellipse cx="0" cy="54" rx="28" ry="11" fill="none" stroke="#8ff5ba" stroke-width="1.8" class="core-ring" />
        <circle cx="0" cy="54" r="4.6" fill="#c6ffa6" filter="url(#glow-emerald)" />
        <text x="0" y="80" text-anchor="middle" fill="#dcffea" font-size="13" letter-spacing="2.4" font-weight="700">青屿 · 源网荷储微网中枢</text>
        <text x="0" y="98" text-anchor="middle" fill="#9cd2bd" font-size="11.5" font-family="monospace" font-weight="600">总负荷 {{ fmt(loadPower, 0) }} kW · 绿电 {{ fmt(greenSharePct, 0) }}%</text>
      </g>

      <!-- ============ 4 HOVERING AI-NATIVE AGENT ROBOTS WITH TELEMETRY LINKS ============ -->
      <g class="twin-bot" transform="translate(480, 86)" @click="$emit('ask-ai', '请作为中枢调度 Agent 汇报当前时刻园区源网荷储实时平衡与最优策略')">
        <g class="bot-bob-1">
          <polygon points="0,12 -42,74 42,74" fill="#6ef3b8" opacity="0.09" class="scan-cone" />
          <line x1="0" y1="-16" x2="0" y2="-23" stroke="#85ffc6" stroke-width="1.8" />
          <circle cx="0" cy="-24" r="2.8" fill="#a8ffda" filter="url(#glow-emerald)" class="beacon-pulse" />
          <rect x="-17" y="-15" width="34" height="25" rx="8" fill="#133d33" stroke="#7cf5be" stroke-width="1.6" filter="url(#glow-emerald)" />
          <rect x="-12" y="-9" width="24" height="12" rx="4" fill="#071916" />
          <circle cx="-5" cy="-3" r="2.5" fill="#9effd6" class="bot-eye-blink" />
          <circle cx="5" cy="-3" r="2.5" fill="#9effd6" class="bot-eye-blink" />
          <rect x="22" y="-15" width="98" height="24" rx="12" fill="#091f1af0" stroke="#62d9a4" stroke-width="1" />
          <text x="71" y="1" text-anchor="middle" fill="#d4ffe9" font-size="10.5" font-weight="600" font-family="monospace">AI 调度 · 在线</text>
        </g>
      </g>

      <g class="twin-bot" transform="translate(216, 336)" @click="$emit('ask-ai', '诊断储能 BMS 温升、EKF 状态估计与循环寿命健康状况')">
        <g class="bot-bob-2">
          <line x1="14" y1="6" x2="54" y2="18" stroke="#75f0c8" stroke-width="1.1" stroke-dasharray="3 3" opacity="0.72" />
          <rect x="-13" y="-11" width="26" height="20" rx="6" fill="#143a35" stroke="#8ef59c" stroke-width="1.4" />
          <rect x="-9" y="-6" width="18" height="9" rx="3" fill="#071815" />
          <circle cx="-3.8" cy="-1.5" r="2" fill="#baffb0" class="bot-eye-blink" />
          <circle cx="3.8" cy="-1.5" r="2" fill="#baffb0" class="bot-eye-blink" />
          <text x="0" y="-16" text-anchor="middle" fill="#bcf7c2" font-size="9.5" font-weight="600" font-family="monospace">BMS Bot</text>
        </g>
      </g>

      <g class="twin-bot" transform="translate(804, 246)" @click="$emit('ask-ai', '评估 AIDC 智算中心通过 Checkpoint 平移与 GPU DVFS 降频的算电协同效益')">
        <g class="bot-bob-3">
          <polygon points="0,11 -26,38 26,38" fill="#5ce1ff" opacity="0.11" class="scan-cone" />
          <rect x="-13" y="-11" width="26" height="20" rx="6" fill="#13384a" stroke="#66e5ff" stroke-width="1.4" filter="url(#glow-cyan)" />
          <rect x="-9" y="-6" width="18" height="9" rx="3" fill="#061720" />
          <circle cx="-3.8" cy="-1.5" r="2" :fill="isPeakPrice ? '#ffd67a' : '#8ef5ff'" class="bot-eye-blink" />
          <circle cx="3.8" cy="-1.5" r="2" :fill="isPeakPrice ? '#ffd67a' : '#8ef5ff'" class="bot-eye-blink" />
          <text x="0" y="-16" text-anchor="middle" fill="#a6f2ff" font-size="9.5" font-weight="600" font-family="monospace">算电 Bot</text>
        </g>
      </g>

      <g class="twin-bot" transform="translate(888, 166)" @click="$emit('ask-ai', '核查当前主电网并网容量裕度与三道物理安全护栏状态')">
        <g class="bot-bob-2">
          <line x1="-13" y1="-5" x2="-52" y2="-28" :stroke="gridNet > gridLimit * 0.8 ? '#ffae70' : '#7ef2c0'" stroke-width="1.1" stroke-dasharray="3 3" opacity="0.72" />
          <rect x="-13" y="-11" width="26" height="20" rx="6" fill="#2e2418" :stroke="gridNet > gridLimit * 0.8 ? '#ffae70' : '#f2cc7e'" stroke-width="1.4" />
          <rect x="-9" y="-6" width="18" height="9" rx="3" fill="#16100a" />
          <circle cx="-3.8" cy="-1.5" r="2" fill="#ffe19e" class="bot-eye-blink" />
          <circle cx="3.8" cy="-1.5" r="2" fill="#ffe19e" class="bot-eye-blink" />
          <text x="0" y="23" text-anchor="middle" fill="#f7da9c" font-size="9.5" font-weight="600" font-family="monospace">护栏哨兵</text>
        </g>
      </g>

      <!-- ============ ZONE 6: AIDC LIQUID-COOLED COMPUTE HALL + CDU HEAT RECOVERY (Bottom-Right) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'aidc' }" transform="translate(804, 326)" tabindex="0" role="button" aria-label="AIDC 液冷智算中心" @click="selectZone('aidc')" @keydown.enter="selectZone('aidc')">
        <ellipse cx="0" cy="22" rx="68" ry="21" fill="#0b1f26" stroke="#2d6678" stroke-width="1.1" />
        <!-- Main AIDC Data Hall -->
        <polygon points="-38,-16 4,-32 42,-16 0,0" fill="#3a8ea5" stroke="#85ecff" stroke-width="1" />
        <polygon points="-38,-16 0,0 0,26 -38,10" fill="url(#aidc-front)" stroke="#2e7488" stroke-width="0.9" />
        <polygon points="0,0 42,-16 42,10 0,26" fill="#0b2530" stroke="#235a6c" stroke-width="0.9" />
        <!-- Roof Cooling Fans (2 spinning units) -->
        <g transform="translate(-8, -17)"><ellipse rx="7" ry="3.2" fill="#0a2029" stroke="#78e8ff" stroke-width="0.8" /></g>
        <g transform="translate(12, -17)"><ellipse rx="7" ry="3.2" fill="#0a2029" stroke="#78e8ff" stroke-width="0.8" /></g>
        <!-- 3 High-Density GPU Rack Columns with Blinking LEDs -->
        <g class="rack-leds">
          <rect x="-32" y="-8" width="7" height="16" rx="1" fill="#071921" stroke="#368096" stroke-width="0.6" />
          <rect x="-22" y="-3.5" width="7" height="16" rx="1" fill="#071921" stroke="#368096" stroke-width="0.6" />
          <rect x="-12" y="1" width="7" height="16" rx="1" fill="#071921" stroke="#368096" stroke-width="0.6" />
          <circle cx="-28.5" cy="-4" r="1.7" fill="#70f5ff" class="led-blink" />
          <circle cx="-18.5" cy="0.5" r="1.7" fill="#85ffb8" class="led-blink" style="animation-delay:0.35s" />
          <circle cx="-8.5" cy="5" r="1.7" fill="#70f5ff" class="led-blink" style="animation-delay:0.7s" />
          <circle cx="-28.5" cy="3" r="1.7" :fill="isPeakPrice ? '#ffd070' : '#85ffb8'" class="led-blink" style="animation-delay:0.2s" />
          <circle cx="-18.5" cy="7.5" r="1.7" fill="#70f5ff" class="led-blink" style="animation-delay:0.55s" />
          <circle cx="-8.5" cy="12" r="1.7" :fill="isPeakPrice ? '#ffd070' : '#85ffb8'" class="led-blink" style="animation-delay:0.95s" />
        </g>
        <!-- External Liquid-Cooling CDU Heat Pump Unit -->
        <g transform="translate(-52, 8)">
          <rect x="-10" y="-8" width="20" height="14" rx="2.5" fill="#3a2118" stroke="#f5a06e" stroke-width="0.9" />
          <text x="0" y="1.5" text-anchor="middle" fill="#ffd9c2" font-size="6.8" font-family="monospace" font-weight="700">CDU</text>
        </g>

        <g transform="translate(-4, 62)" class="node-tag">
          <rect x="-108" y="-24" width="216" height="50" rx="10" fill="#091d24f2" :stroke="activeZone === 'aidc' ? '#70e8ff' : '#2f6a7d'" stroke-width="1.2" />
          <text x="-94" y="-5" fill="#92d4e8" font-size="11" font-weight="600" letter-spacing="0.6">AIDC · 1.2MW 液冷智算</text>
          <text x="-94" y="16" fill="#ebfcff" font-size="16" font-family="monospace" font-weight="700">
            {{ fmt(aidcLiveKw, 0) }}<tspan font-size="10.5" fill="#8cc6d6"> kW</tspan>
            <tspan dx="6" font-size="11" :fill="isPeakPrice ? '#ffd680' : '#7cf5c4'">{{ isPeakPrice ? 'DVFS降频' : '满载训练' }}</tspan>
          </text>
        </g>
      </g>

      <!-- ============ ZONE 7: ECO-WATER CLARIFIER + BIOGAS DOME + PEM H2 TANKS (Bottom-Center-Right) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'water_h2' }" transform="translate(558, 362)" tabindex="0" role="button" aria-label="生态水务与PEM绿氢耦合站" @click="selectZone('water_h2')" @keydown.enter="selectZone('water_h2')">
        <ellipse cx="0" cy="16" rx="64" ry="18" fill="#091f22" stroke="#2c6b6e" stroke-width="1.1" />
        <!-- Circular Biochemical Clarifier Basin with Rotating Scraper Bridge & Ripples -->
        <g transform="translate(-24, 6)">
          <ellipse cx="0" cy="0" rx="22" ry="10" fill="#124e56" stroke="#68eee6" stroke-width="1.1" />
          <ellipse cx="0" cy="0" rx="12" ry="5.5" fill="none" stroke="#a6fff8" stroke-width="0.9" class="core-ring" />
          <g class="clarifier-bridge">
            <line x1="-18" y1="0" x2="18" y2="0" stroke="#c8fffb" stroke-width="1.5" />
            <circle r="2.5" fill="#ffffff" />
          </g>
        </g>
        <!-- Anaerobic Biogas Dome -->
        <g transform="translate(4, -6)">
          <path d="M -9 4 A 9 9 0 0 1 9 4 Z" fill="#276e5a" stroke="#8ff5c4" stroke-width="0.9" />
          <ellipse cx="0" cy="4" rx="9" ry="3.2" fill="#154438" stroke="#62cfa0" stroke-width="0.8" />
        </g>
        <!-- PEM Electrolyzer Module + Twin Vertical H2 Pressure Cylinders -->
        <g transform="translate(28, 0)">
          <rect x="-12" y="-12" width="16" height="18" rx="3" fill="#1a584e" stroke="#7ef5c4" stroke-width="0.95" />
          <text x="-4" y="0" text-anchor="middle" fill="#e4fff3" font-size="7.5" font-family="monospace" font-weight="700">H₂</text>
          <rect x="7" y="-14" width="6.5" height="20" rx="3.2" fill="#3a6b5e" stroke="#fbbf24" stroke-width="0.85" />
          <rect x="15.5" y="-14" width="6.5" height="20" rx="3.2" fill="#3a6b5e" stroke="#fbbf24" stroke-width="0.85" />
        </g>

        <g transform="translate(2, 50)" class="node-tag">
          <rect x="-98" y="-22" width="196" height="46" rx="10" fill="#091e20f2" :stroke="activeZone === 'water_h2' ? '#6ef2e6' : '#2e6568'" stroke-width="1.2" />
          <text x="-84" y="-4" fill="#92d4cf" font-size="11" font-weight="600" letter-spacing="0.6">WATER & H₂ · 水氢沼气循环</text>
          <text x="-84" y="15" fill="#ebfffd" font-size="14.5" font-family="monospace" font-weight="700">
            回用 {{ fmt(waterReusePct, 0) }}% · 制氢 {{ fmt(h2RateKg, 1) }} kg/h
          </text>
        </g>
      </g>
    </svg>

    <!-- Multi-Physics Conduit Legend Strip -->
    <div class="twin-conduit-legend">
      <span><i style="background:#8ef5a8"></i>绿电直流/交流汇流</span>
      <span><i style="background:#57d4f2"></i>储能充放 / 算力供电</span>
      <span><i style="background:#f2b86d"></i>110kV 主网购售联络</span>
      <span><i style="background:#f59c6c"></i>液冷余热回收管网</span>
      <span><i style="background:#fbbf24"></i>余电制氢 / 沼气 CHP 回馈</span>
    </div>

    <!-- Interactive 24h Time-of-Use Tariff Spectrum Bar -->
    <div v-if="series?.length" class="tariff-spectrum" aria-label="24小时分时电价光谱轴">
      <button
        v-for="(item, idx) in series.slice(0, 24)"
        :key="item.timestamp"
        type="button"
        :class="['tariff-tick', tariffClass(item.price_cny_kwh), { active: idx === hourNum }]"
        :title="`${item.timestamp.slice(11, 16)} · 电价 ${item.price_cny_kwh} 元/kWh · 负荷 ${Math.round(item.load_kw)} kW`"
        @click="$emit('select-hour', idx)"
      >
        <i></i>
        <span v-if="idx % 3 === 0">{{ item.timestamp.slice(11, 13) }}</span>
      </button>
    </div>

    <!-- Interactive Zone Inspector HUD Drawer -->
    <div v-if="zoneDetail" class="zone-inspector" role="region" aria-live="polite">
      <div class="zone-inspector-head">
        <div>
          <span class="eyebrow">{{ zoneDetail.code }}</span>
          <h4>{{ zoneDetail.title }}</h4>
        </div>
        <div class="inspector-actions">
          <button class="button primary compact-btn" @click="triggerZoneClosedLoop">→ 发起闭环处置</button>
          <button class="button secondary compact-btn" @click="$emit('ask-ai', zoneDetail.aiPrompt)">✨ 问 AI 诊断该节点</button>
          <button class="text-button" @click="activeZone = null">✕ 收起</button>
        </div>
      </div>
      <div class="zone-metrics">
        <div v-for="m in zoneDetail.metrics" :key="m.label">
          <span>{{ m.label }}</span>
          <b>{{ m.value }}</b>
        </div>
      </div>
      <p class="zone-note">{{ zoneDetail.note }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  snapshot: { type: Object, required: true },
  series: { type: Array, default: () => [] },
  assumptions: { type: Object, default: () => ({}) },
  bmsHealth: { type: Object, default: () => ({}) },
  aidcSynergy: { type: Object, default: () => ({}) },
  weatherSummary: { type: Object, default: null },
  activeShadow: { type: Object, default: null },
})
defineEmits(['ask-ai', 'select-hour'])

const activeZone = ref(null)
const fmt = (n, d = 1) => Number.isFinite(Number(n)) ? Number(n).toLocaleString('zh-CN', { minimumFractionDigits: d, maximumFractionDigits: d }) : '—'

const pvPanels = [
  { x: -34, y: -6 }, { x: -8, y: -12 }, { x: 18, y: -18 },
  { x: -24, y: 12 }, { x: 2, y: 6 }, { x: 28, y: 0 },
]
const turbines = [
  { x: -26, y: 4, s: 0.94 },
  { x: 2, y: -6, s: 0.82 },
  { x: 20, y: 10, s: 1.05 },
]

const weatherRegime = computed(() => props.snapshot?.weather_regime || props.weatherSummary?.regime || 'sunny')
const weatherBadge = computed(() => {
  const r = weatherRegime.value
  const temp = props.snapshot?.ambient_temp_c ?? props.weatherSummary?.max_temp_c ?? 26
  const labels = { sunny: '☀️ 晴朗高光', cloudy: '⛅ 多云交替', rainy: '🌧️ 梅雨弱光', heatwave: '🔥 高温热浪', gale: '🌬️ 强风大发' }
  return `${labels[r] || '☀️ 晴朗'} · ${Number(temp).toFixed(1)}°C`
})

function triggerZoneClosedLoop() {
  if (!zoneDetail.value) return
  window.dispatchEvent(new CustomEvent('qingyu:create-closed-loop', {
    detail: {
      source_module: 'digital_twin',
      title: `孪生节点处置：${zoneDetail.value.title}`,
      detail: zoneDetail.value.note,
      day: (props.snapshot?.timestamp || '2026-10-08').slice(0, 10),
      severity: 'warning',
      snapshot: { zone: activeZone.value, hour: props.snapshot?.timestamp?.slice(11, 16) },
    },
  }))
}

const stars = [
  { x: 78, y: 34, r: 1.3, delay: '0s' }, { x: 176, y: 24, r: 1.0, delay: '0.8s' },
  { x: 274, y: 42, r: 1.4, delay: '1.4s' }, { x: 372, y: 20, r: 1.1, delay: '0.3s' },
  { x: 580, y: 26, r: 1.3, delay: '1.1s' }, { x: 684, y: 38, r: 1.0, delay: '0.5s' },
  { x: 784, y: 22, r: 1.5, delay: '1.7s' }, { x: 890, y: 46, r: 1.1, delay: '0.9s' },
]

const hourNum = computed(() => {
  const ts = props.snapshot?.timestamp || ''
  const h = parseInt(ts.slice(11, 13), 10)
  return Number.isFinite(h) ? h : 12
})
const isNight = computed(() => hourNum.value < 6 || hourNum.value >= 19)
const isPeakPrice = computed(() => Number(props.snapshot?.price_cny_kwh || 0) >= 0.95)

const celestialPos = computed(() => {
  const t = isNight.value
    ? ((hourNum.value >= 19 ? hourNum.value - 19 : hourNum.value + 5) / 11)
    : ((hourNum.value - 6) / 13)
  const clamped = Math.max(0.05, Math.min(0.95, t))
  const x = 110 + clamped * 740
  const y = 74 - Math.sin(clamped * Math.PI) * 52
  return { x: x.toFixed(1), y: y.toFixed(1) }
})

const atmosphereStyle = computed(() => {
  if (isNight.value) {
    return { background: 'radial-gradient(ellipse at 50% 8%, rgba(44, 102, 152, 0.28), rgba(8, 22, 20, 0) 70%)' }
  }
  const noonFactor = Math.sin(Math.max(0, Math.min(1, (hourNum.value - 6) / 13)) * Math.PI)
  return {
    background: `radial-gradient(ellipse at ${14 + ((hourNum.value - 6) / 13) * 72}% 10%, rgba(126, 232, 174, ${(0.14 + noonFactor * 0.18).toFixed(2)}), rgba(11, 28, 23, 0) 70%)`,
  }
})

const pvPower = computed(() => Number(props.snapshot?.pv_kw || 0))
const windPower = computed(() => Number(props.snapshot?.wind_kw || 0))
const loadPower = computed(() => Number(props.snapshot?.load_kw || 0))
const gridImport = computed(() => Number(props.snapshot?.grid_import_kw || 0))
const gridExport = computed(() => Number(props.snapshot?.grid_export_kw || 0))
const gridNet = computed(() => gridImport.value - gridExport.value)
const chargeKw = computed(() => Number(props.snapshot?.charge_kw || 0))
const dischargeKw = computed(() => Number(props.snapshot?.discharge_kw || 0))
const storageNet = computed(() => dischargeKw.value - chargeKw.value)
const socPct = computed(() => Number(props.snapshot?.soc || 0))
const gridLimit = computed(() => Number(props.assumptions?.grid_limit_kw || 5000))
const aidcBaseKw = computed(() => Number(props.aidcSynergy?.it_load_kw || 800))
const aidcLiveKw = computed(() => {
  const pue = Number(props.aidcSynergy?.pue || 1.2)
  const factor = isPeakPrice.value ? 0.68 : 1.0
  return aidcBaseKw.value * pue * factor
})

const greenSharePct = computed(() => {
  if (loadPower.value <= 0) return 0
  const clean = Math.max(0, pvPower.value + windPower.value + dischargeKw.value - chargeKw.value)
  return Math.min(100, (clean / loadPower.value) * 100)
})

const waterReusePct = computed(() => {
  const w = Number(props.snapshot?.water_m3 || 0)
  const rw = Number(props.snapshot?.reused_water_m3 || 0)
  return w > 0 ? (rw / w) * 100 : 80
})
const h2RateKg = computed(() => Math.min(gridExport.value, 500) / 55.0)
const tariffClass = (p) => Number(p) >= 0.95 ? 'peak' : Number(p) <= 0.4 ? 'valley' : 'flat'

const socFillPx = computed(() => Math.max(2, Math.min(22, (socPct.value / 100) * 22)))
const socColor = computed(() => socPct.value < 30 ? '#f0a66e' : socPct.value > 75 ? '#8ff5b5' : '#65e2d0')
const storageStateLabel = computed(() => chargeKw.value > 1 ? '充电中' : dischargeKw.value > 1 ? '放电中' : '待机')
const loadGlowColor = computed(() => loadPower.value > 3800 ? '#f6d884' : '#a4f5c2')

const turbineDuration = computed(() => {
  if (windPower.value < 5) return '22s'
  const dur = Math.max(0.9, 6.8 - (windPower.value / 1400) * 5.2)
  return dur.toFixed(2) + 's'
})

const netGridStatus = computed(() => {
  if (gridExport.value > 1) return { label: `绿电盈余外送 ${fmt(gridExport.value, 0)} kW`, cls: 'mint' }
  if (gridImport.value > gridLimit.value * 0.85) return { label: '电网接入负荷预警', cls: 'warn' }
  return { label: '微网功率平衡运行', cls: 'ok' }
})

function flowSpec(id, d, power, color, particleColor, badge = null, filter = 'url(#glow-emerald)', dashed = false) {
  const norm = Math.min(1, Math.max(0, power / 2500))
  return {
    id, d, power, color, particleColor, badge, filter, dashed,
    width: (2.0 + norm * 3.0).toFixed(1),
    dur: Math.max(1.0, 3.2 - norm * 1.9).toFixed(2),
    radius: (2.8 + norm * 1.8).toFixed(1),
    particles: power > 950 ? 4 : 2,
  }
}

const flows = computed(() => {
  const solarPath = 'M 206 138 Q 326 156 426 198'
  const windPath = 'M 172 274 Q 292 256 422 224'
  // Direct green DC coupling bypass when renewable charges BESS
  const greenToBessPower = (pvPower.value + windPower.value > 500 && chargeKw.value > 1) ? chargeKw.value : 0
  const greenToBessPath = 'M 174 286 Q 214 338 268 354'

  const storagePath = chargeKw.value > 1
    ? 'M 446 266 Q 382 308 354 344'
    : 'M 354 344 Q 382 308 446 266'
  const gridPath = gridExport.value > 1
    ? 'M 538 198 Q 652 156 762 138'
    : 'M 762 138 Q 652 156 538 198'
  const aidcPowerPath = 'M 548 238 Q 664 274 756 314'
  const aidcHeatPath = 'M 750 334 Q 644 316 540 256'
  const h2PowerPath = 'M 500 268 Q 536 314 576 348'
  const waterReusePath = 'M 532 356 Q 488 318 468 272'

  return [
    flowSpec('solar', solarPath, pvPower.value, '#8ef5a8', '#ecffe4', { x: 312, y: 158, text: `光伏 ${fmt(pvPower.value, 0)}kW` }),
    flowSpec('wind', windPath, windPower.value, '#5de5dc', '#dcfffd', { x: 286, y: 248, text: `风电 ${fmt(windPower.value, 0)}kW` }, 'url(#glow-cyan)'),
    flowSpec('green_bess', greenToBessPath, greenToBessPower, '#74f5bc', '#dfffee', null, 'url(#glow-emerald)', true),
    flowSpec(
      'storage',
      storagePath,
      Math.max(chargeKw.value, dischargeKw.value),
      chargeKw.value > 1 ? '#57d4f2' : '#b7f279',
      chargeKw.value > 1 ? '#d8f8ff' : '#f2ffd4',
      { x: 386, y: 312, text: (chargeKw.value > 1 ? '充 ' : '放 ') + fmt(Math.max(chargeKw.value, dischargeKw.value), 0) + 'kW' },
    ),
    flowSpec(
      'grid',
      gridPath,
      Math.max(gridImport.value, gridExport.value),
      gridExport.value > 1 ? '#64f0b4' : '#f2b86d',
      gridExport.value > 1 ? '#dcffef' : '#fff0d6',
      { x: 656, y: 158, text: (gridExport.value > 1 ? '上网 ' : '购电 ') + fmt(Math.max(gridImport.value, gridExport.value), 0) + 'kW' },
      gridExport.value > 1 ? 'url(#glow-emerald)' : 'url(#glow-amber)',
    ),
    flowSpec('aidc_power', aidcPowerPath, aidcLiveKw.value, '#5ad6f5', '#e0faff', { x: 668, y: 274, text: `智算 ${fmt(aidcLiveKw.value, 0)}kW` }, 'url(#glow-cyan)'),
    flowSpec('aidc_heat', aidcHeatPath, aidcBaseKw.value * 0.68, '#f59c6c', '#ffe5d4', { x: 638, y: 316, text: '液冷余热回收' }, 'url(#glow-amber)', true),
    flowSpec('h2_power', h2PowerPath, 160 + Math.min(gridExport.value, 500), '#fbbf24', '#fff3c4', gridExport.value > 50 ? { x: 588, y: 326, text: `制氢 ${fmt(h2RateKg.value, 1)}kg/h` } : null, 'url(#glow-amber)', true),
    flowSpec('water_chp', waterReusePath, 180, '#5ef2dc', '#e0fffb', null, 'url(#glow-cyan)', true),
  ]
})

function selectZone(id) {
  activeZone.value = activeZone.value === id ? null : id
}

const zoneDetail = computed(() => {
  if (!activeZone.value) return null
  const s = props.snapshot
  const map = {
    solar: {
      code: 'ZONE 01 / DISTRIBUTED PV & INVERTER',
      title: '屋顶分布式光伏方阵与组串逆变器站',
      aiPrompt: '分析今日光伏出力曲线与绿电直连 650 号文就地消纳率，如何减少余电外送？',
      metrics: [
        { label: '当前交流出力', value: `${fmt(pvPower.value, 1)} kW` },
        { label: '装机容量 / 辐照', value: `5.0 MWp · ${fmt(s.ghi_w_m2 || 0, 0)} W/m²` },
        { label: '优先消纳流向', value: pvPower.value > 1 ? '直供微网 + 储能直流快充' : '夜间零出力待机' },
      ],
      note: '基于单二极管温度修正模型实时追踪光伏出力，优先就地供应精密制造与 AIDC 智算负荷，余电自动引导至储能或 PEM 电解槽。',
    },
    wind: {
      code: 'ZONE 02 / DISTRIBUTED WIND & TRANSFORMER',
      title: '分散式永磁直驱风电矩阵与 35kV 箱变',
      aiPrompt: '评估分散式风电在夜间的 24/7 CFE 绿电支撑作用与跨昼夜长时储能配合方案',
      metrics: [
        { label: '当前出力', value: `${fmt(windPower.value, 1)} kW` },
        { label: '实测风速 / 装机', value: `${fmt(s.wind_speed_ms || 6.2, 1)} m/s · 3.0 MW` },
        { label: '风光互补贡献', value: `${fmt((windPower.value / Math.max(1, loadPower.value)) * 100, 1)}% 负荷` },
      ],
      note: '桨叶转速随风速三次方功率曲线实时联动，夜间与阴雨天有效填补光伏空窗，提升 24/7 小时级绿电同步匹配度。',
    },
    storage: {
      code: 'ZONE 03 / GRID-FORMING LIQUID-COOLED BESS',
      title: '构网型液冷共享储能电站与 PCS 变流舱',
      aiPrompt: '对比 HiGHS MILP 与不确定性鲁棒优化下，储能如何兼顾峰谷套利、BMS 温升安全与防逆流约束？',
      metrics: [
        { label: '当前状态 / 功率', value: `${storageStateLabel.value} · ${fmt(Math.abs(storageNet.value), 1)} kW` },
        { label: '实时荷电 SOC', value: `${fmt(socPct.value, 1)}% (20%–90%安全窗)` },
        { label: 'BMS 日循环 / 温升', value: `${props.bmsHealth?.efc_daily ?? 0} EFC · ${props.bmsHealth?.est_peak_temp_c ?? 26}°C` },
      ],
      note: '配备构网型 VSG 变流器与一阶 RC-EKF 状态估计护栏，支持低谷/负电价充电、峰段放电削峰及期末 SOC 自动回归初始值。',
    },
    grid: {
      code: 'ZONE 04 / 110kV PCC SUBSTATION & SOP',
      title: '110kV 主网双回联络、主变与智能软开关 SOP',
      aiPrompt: '核查当前时段主电网并网容量裕度、节点 LMP 阻塞风险与 1192 号文接网容量压减空间',
      metrics: [
        { label: '当前交互功率', value: `${gridNet.value >= 0 ? '购电 ' : '外送 '}${fmt(Math.abs(gridNet.value), 1)} kW` },
        { label: '并网接入红线', value: `${fmt(gridLimit.value, 0)} kW (占比 ${fmt((Math.max(0, gridNet.value) / gridLimit.value) * 100, 1)}%)` },
        { label: '目录 / 现货 LMP', value: `${fmt(s.price_cny_kwh, 2)} / ${fmt(s.da_lmp_cny ?? s.price_cny_kwh, 3)} 元` },
      ],
      note: '由物理护栏哨兵实时监控接入上限与 650 号文反送 ≤20% 红线，联合 SOP 柔性变流器治理高光伏渗透过电压。',
    },
    load: {
      code: 'ZONE 05 / ZERO-CARBON CAMPUS MICROGRID CORE',
      title: '青屿精密制造厂房与 10kV 零碳微网中枢',
      aiPrompt: '按发改环资〔2025〕910号文电力等价值口径核验今日园区零碳达标状态并给出优化建议',
      metrics: [
        { label: '全园区总负荷', value: `${fmt(loadPower.value, 1)} kW` },
        { label: '瞬时功率平衡偏差', value: `${fmt(Math.abs(s.balance_error_kw || 0), 4)} kW` },
        { label: '24/7 小时绿电匹配', value: `${fmt(greenSharePct.value, 1)}%` },
      ],
      note: '统筹能源侧（源网荷储）、碳管理侧、资产金融侧与 AI 运营侧的实时能量守恒总枢纽，功率平衡偏差严格收敛至 0.000 kW。',
    },
    aidc: {
      code: 'ZONE 06 / AIDC COMPUTE-POWER SYNERGY & CDU',
      title: '零碳液冷智算中心与 CDU 余热回收站',
      aiPrompt: '量化评估 AIDC 智算中心通过离线训练 Checkpoint 平移、GPU DVFS 降频与液冷余热回收的综合降本减碳收益',
      metrics: [
        { label: '实时算电负荷', value: `${fmt(aidcLiveKw.value, 1)} kW (PUE ${props.aidcSynergy?.pue ?? 1.2})` },
        { label: '当前调控策略', value: isPeakPrice.value ? '峰段 GPU DVFS 15% + 训练平移' : '低谷/高绿电满载训练' },
        { label: '液冷余热替燃气', value: `${props.aidcSynergy?.liquid_heat_recovery?.gas_displaced_m3 ?? 0} m³/日` },
      ],
      note: '依据 CMOS 动态功耗公式 P ∝ V²·f 实施峰段温和降频（降功耗约 30%，SLA 零违约），并将 68% 液冷余热经 CDU 热泵回供园区采暖。',
    },
    water_h2: {
      code: 'ZONE 07 / ECO-WATER, BIOGAS CHP & PEM H2',
      title: '生态水务资源化、厌氧沼气 CHP 与 PEM 制氢站',
      aiPrompt: '评估园区中水回用率、厌氧产沼气发电回馈及新能源余电 PEM 制氢的氢电协同空间',
      metrics: [
        { label: '小时用水 / 中水回用', value: `${fmt(s.water_m3, 1)} / ${fmt(s.reused_water_m3, 1)} m³ (${fmt(waterReusePct.value, 1)}%)` },
        { label: '实时 PEM 理论制氢', value: `${fmt(h2RateKg.value, 2)} kgH₂/h` },
        { label: '水-氢-能闭环', value: 'COD 厌氧产沼回馈 + 余电消纳' },
      ],
      note: '实现工业废水深度回用（目标 ≥80%）、有机负荷厌氧产沼气回馈微网，并在午间余电/负电价时段由 MILP 调度启停 PEM 电解槽制取绿氢。',
    },
  }
  return map[activeZone.value]
})
</script>

<style scoped>
.twin-stage {
  position: relative;
  border-radius: 14px;
  overflow: hidden;
  background: linear-gradient(180deg, #071713 0%, #0b201b 52%, #061310 100%);
  border: 1px solid rgba(110, 240, 190, 0.24);
  transition: background 0.6s ease;
}
.twin-stage.is-night {
  background: linear-gradient(180deg, #061119 0%, #091c22 52%, #051114 100%);
}
.twin-atmosphere {
  position: absolute;
  inset: 0;
  pointer-events: none;
  transition: background 0.55s ease;
}
.twin-grid-floor {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(96, 178, 146, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(96, 178, 146, 0.05) 1px, transparent 1px);
  background-size: 32px 32px;
  mask-image: radial-gradient(ellipse at 50% 56%, black 26%, transparent 78%);
  pointer-events: none;
}
.twin-scanline {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent 0%, rgba(114, 245, 190, 0.045) 50%, transparent 100%);
  background-size: 100% 180px;
  animation: twinScan 7s linear infinite;
  pointer-events: none;
}
@keyframes twinScan { from { background-position: 0 -180px; } to { background-position: 0 475px; } }
.twin-hud-top {
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 12px 14px 4px;
}
.hud-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(8, 25, 21, 0.86);
  border: 1px solid rgba(80, 145, 120, 0.42);
  color: #bce0cf;
  font-size: 12px;
  backdrop-filter: blur(8px);
}
.hud-chip b { color: #f2fff7; font-family: monospace; font-weight: 700; font-size: 12.5px; }
.hud-chip .text-amber { color: #ffd47a; }
.hud-dot { width: 8px; height: 8px; border-radius: 50%; background: #7bf0a5; box-shadow: 0 0 8px #7bf0a5; }
.hud-dot.warn { background: #ff9c6e; box-shadow: 0 0 10px #ff9c6e; }
.hud-dot.mint { background: #64f5d2; box-shadow: 0 0 10px #64f5d2; }
.twin-svg { position: relative; z-index: 1; display: block; width: 100%; height: auto; }
.twin-zone { cursor: pointer; outline: none; transition: filter 0.25s ease; }
.twin-zone:hover, .twin-zone:focus-visible, .twin-zone.selected { filter: drop-shadow(0 0 12px rgba(132, 245, 186, 0.42)); }
.twin-bot { cursor: pointer; transition: filter 0.22s ease; }
.twin-bot:hover { filter: drop-shadow(0 0 14px rgba(122, 248, 200, 0.85)); }
.bot-bob-1 { animation: botBob 3.4s ease-in-out infinite; }
.bot-bob-2 { animation: botBob 4.1s ease-in-out infinite -1.2s; }
.bot-bob-3 { animation: botBob 3.7s ease-in-out infinite -2.1s; }
@keyframes botBob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
.scan-cone { animation: scanPulse 2.8s ease-in-out infinite; }
@keyframes scanPulse { 0%, 100% { opacity: 0.06; } 50% { opacity: 0.19; } }
.bot-eye-blink { transform-box: fill-box; transform-origin: center; animation: eyeBlink 4.6s infinite; }
@keyframes eyeBlink { 0%, 92%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.15); } }
.turbine-rotor { transform-box: fill-box; transform-origin: 50% 50%; animation: spinRotor 3s linear infinite; }
@keyframes spinRotor { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.clarifier-bridge { transform-box: fill-box; transform-origin: center; animation: spinRotor 16s linear infinite; }
.sun-rays { animation: spinRotor 28s linear infinite; }
.busbar-flow { animation: busMarch 6s linear infinite; }
@keyframes busMarch { from { stroke-dashoffset: 0; } to { stroke-dashoffset: -64; } }
.dash-march { animation: dashMarch 1.8s linear infinite; }
@keyframes dashMarch { from { stroke-dashoffset: 24; } to { stroke-dashoffset: 0; } }
.core-ring { transform-box: fill-box; transform-origin: center; animation: pulseRing 2.6s ease-out infinite; }
@keyframes pulseRing { 0% { opacity: 0.9; transform: scale(0.84); } 100% { opacity: 0; transform: scale(1.65); } }
.radar-wave { transform-box: fill-box; transform-origin: center; animation: radarPulse 4.6s ease-out infinite; }
@keyframes radarPulse { 0% { opacity: 0.4; transform: scale(0.76); } 100% { opacity: 0; transform: scale(1.16); } }
.pv-shimmer { animation: shimmer 3.6s ease-in-out infinite; }
@keyframes shimmer { 0%, 100% { opacity: 0.06; } 50% { opacity: 0.34; } }
.star-twinkle { animation: twinkle 3s ease-in-out infinite; }
@keyframes twinkle { 0%, 100% { opacity: 0.25; } 50% { opacity: 0.95; } }
.led-blink { animation: ledFlash 1.8s ease-in-out infinite; }
@keyframes ledFlash { 0%, 100% { opacity: 0.32; } 50% { opacity: 1; } }
.beacon-pulse { animation: ledFlash 1.5s ease-in-out infinite; }
.soc-bar-anim { transition: y 0.35s ease, height 0.35s ease; }

.twin-conduit-legend {
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 16px;
  padding: 2px 14px 6px;
  font-size: 11.5px;
  color: #9ec4b6;
}
.twin-conduit-legend span { display: inline-flex; align-items: center; gap: 6px; }
.twin-conduit-legend i { display: inline-block; width: 12px; height: 3px; border-radius: 2px; }

.zone-inspector {
  position: relative;
  z-index: 2;
  margin: 4px 14px 14px;
  padding: 15px 18px;
  border-radius: 12px;
  background: rgba(9, 24, 20, 0.94);
  border: 1px solid rgba(116, 224, 174, 0.45);
  backdrop-filter: blur(14px);
  animation: inspectorIn 0.22s ease-out;
}
@keyframes inspectorIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
.zone-inspector-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.zone-inspector-head h4 { margin: 4px 0 0; font-size: 15.5px; color: #ebfff2; font-weight: 600; }
.inspector-actions { display: flex; align-items: center; gap: 10px; }
.zone-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 12px 0 10px; }
.zone-metrics > div { background: rgba(18, 45, 36, 0.65); border: 1px solid rgba(68, 126, 100, 0.42); border-radius: 8px; padding: 10px 12px; }
.zone-metrics span { display: block; font-size: 11px; color: #92bda8; }
.zone-metrics b { display: block; margin-top: 4px; font-size: 14px; color: #e8ffef; font-family: monospace; }
.zone-note { margin: 0; font-size: 12.5px; line-height: 1.75; color: #a7c9b8; }

.tariff-spectrum {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: repeat(24, minmax(0, 1fr));
  gap: 3px;
  padding: 2px 14px 12px;
}
.tariff-tick { border: 0; background: none; padding: 2px 0; display: flex; flex-direction: column; align-items: center; gap: 4px; cursor: pointer; }
.tariff-tick i { display: block; width: 100%; height: 6px; border-radius: 3px; opacity: 0.48; transition: all 0.18s; }
.tariff-tick.valley i { background: #38bdf8; }
.tariff-tick.flat i { background: #4ade80; }
.tariff-tick.peak i { background: #fbbf24; }
.tariff-tick.active i { height: 9px; opacity: 1; box-shadow: 0 0 10px currentColor; }
.tariff-tick span { font-size: 10px; font-family: monospace; color: #8cb5a4; }
.tariff-tick.active span { color: #ecfff4; font-weight: 700; }

.weather-chip { border-color: rgba(94, 224, 245, 0.35) !important; color: #b7f2ff !important; }
.shadow-chip { border-color: rgba(118, 245, 190, 0.55) !important; background: rgba(18, 68, 55, 0.78) !important; color: #9effd0 !important; animation: shadowGlow 2.4s ease-in-out infinite; }
@keyframes shadowGlow { 0%, 100% { box-shadow: 0 0 8px rgba(118, 245, 190, 0.25); } 50% { box-shadow: 0 0 18px rgba(118, 245, 190, 0.55); } }
.cloud-drift-1 { animation: cloudDrift 18s ease-in-out infinite alternate; }
.cloud-drift-2 { animation: cloudDrift 22s ease-in-out infinite alternate-reverse; }
@keyframes cloudDrift { from { transform: translateX(-28px); } to { transform: translateX(34px); } }
.rain-streak { animation: rainFall 1.1s linear infinite; }
@keyframes rainFall { from { stroke-dashoffset: 0; } to { stroke-dashoffset: -32; } }
.wind-gust { animation: windFlow 2.6s linear infinite; }
@keyframes windFlow { from { stroke-dashoffset: 68; } to { stroke-dashoffset: 0; } }
.heat-shimmer { animation: heatPulse 3s ease-in-out infinite; }
@keyframes heatPulse { 0%, 100% { opacity: 0.45; } 50% { opacity: 0.9; } }
@media (max-width: 720px) { .zone-metrics { grid-template-columns: 1fr; } }
@media (prefers-reduced-motion: reduce) {
  .turbine-rotor, .clarifier-bridge, .sun-rays, .core-ring, .radar-wave, .pv-shimmer, .star-twinkle, .led-blink, .beacon-pulse, .twin-scanline, .busbar-flow, .dash-march { animation: none !important; }
}
</style>
