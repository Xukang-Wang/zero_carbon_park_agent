<template>
  <div class="twin-stage" :class="{ 'is-night': isNight }">
    <div class="twin-atmosphere" :style="atmosphereStyle" aria-hidden="true"></div>
    <div class="twin-grid-floor" aria-hidden="true"></div>
    <div class="twin-scanline" aria-hidden="true"></div>

    <!-- Top Glassmorphic Telemetry HUD -->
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
    </div>

    <svg viewBox="0 0 900 420" class="twin-svg" role="img" aria-label="青屿零碳园区 2.5D 交互式能源与算电协同数字孪生">
      <defs>
        <filter id="glow-emerald" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="4" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <filter id="glow-amber" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="4.5" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <filter id="glow-cyan" x="-35%" y="-35%" width="170%" height="170%">
          <feGaussianBlur stdDeviation="4" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <linearGradient id="tower-front" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#317362" />
          <stop offset="100%" stop-color="#0d251f" />
        </linearGradient>
        <linearGradient id="tower-side" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1e4b40" />
          <stop offset="100%" stop-color="#081915" />
        </linearGradient>
        <linearGradient id="aidc-front" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#225e6e" />
          <stop offset="100%" stop-color="#0b222c" />
        </linearGradient>
        <linearGradient id="pv-glass" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" :stop-color="pvPower > 50 ? '#85ffbf' : '#254a42'" />
          <stop offset="50%" :stop-color="pvPower > 50 ? '#35a37e' : '#183730'" />
          <stop offset="100%" :stop-color="pvPower > 50 ? '#185c49' : '#0f241f'" />
        </linearGradient>
        <linearGradient id="soc-liquid" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0%" :stop-color="socColor" stop-opacity="0.96" />
          <stop offset="100%" stop-color="#d4ffde" stop-opacity="0.96" />
        </linearGradient>
        <radialGradient id="core-halo" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#6ef3b8" stop-opacity="0.4" />
          <stop offset="60%" stop-color="#2ca880" stop-opacity="0.1" />
          <stop offset="100%" stop-color="#2ca880" stop-opacity="0" />
        </radialGradient>
      </defs>

      <!-- Night Starfield (twinkles gently at night) -->
      <g v-if="isNight" class="starfield">
        <circle v-for="(st, idx) in stars" :key="idx" :cx="st.x" :cy="st.y" :r="st.r" fill="#d2ecff" :style="{ animationDelay: st.delay }" class="star-twinkle" />
      </g>

      <!-- Celestial Sun / Moon Orbital Arc -->
      <path d="M 105 76 Q 450 -20 795 76" fill="none" stroke="#4d8572" stroke-opacity="0.28" stroke-dasharray="4 6" />
      <g :transform="`translate(${celestialPos.x}, ${celestialPos.y})`" class="celestial-body">
        <g v-if="!isNight" class="sun-rays">
          <line v-for="ang in [0,45,90,135,180,225,270,315]" :key="ang" x1="0" y1="-17" x2="0" y2="-23" stroke="#ffe18c" stroke-width="1.5" stroke-linecap="round" :transform="`rotate(${ang})`" opacity="0.65" />
        </g>
        <circle :r="isNight ? 9.5 : 12.5" :fill="isNight ? '#bfe0ff' : '#ffdd82'" :filter="isNight ? 'url(#glow-cyan)' : 'url(#glow-amber)'" opacity="0.95" />
        <circle v-if="isNight" cx="4" cy="-2" r="7.5" fill="#0d2028" />
        <circle v-if="!isNight" r="24" fill="#ffd97d" opacity="0.13" />
      </g>

      <!-- Isometric Campus Ground Platform + Holographic Radar Sweep -->
      <polygon points="450,118 665,208 450,298 235,208" fill="#0e2620" stroke="#366e5b" stroke-width="1.2" opacity="0.94" />
      <polygon points="450,136 635,214 450,286 265,214" fill="url(#core-halo)" />
      <ellipse cx="450" cy="212" rx="145" ry="56" fill="none" stroke="#6ef0be" stroke-width="0.9" stroke-opacity="0.25" class="radar-wave" />

      <!-- ============ 6 REAL PHYSICAL ENERGY & HEAT FLOW CONDUITS ============ -->
      <g v-for="flow in flows" :key="flow.id" class="flow-group">
        <path :d="flow.d" fill="none" stroke="#1a3730" stroke-width="4" stroke-linecap="round" />
        <path
          v-if="flow.power > 1"
          :d="flow.d"
          fill="none"
          :stroke="flow.color"
          :stroke-width="flow.width"
          stroke-linecap="round"
          stroke-opacity="0.72"
          :stroke-dasharray="flow.dashed ? '6 5' : undefined"
          :filter="flow.filter"
          class="active-conduit"
        />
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
        <!-- Mid-conduit live power flow micro-badge -->
        <g v-if="flow.power > 1 && flow.badge" :transform="`translate(${flow.badge.x}, ${flow.badge.y})`">
          <rect x="-40" y="-10" width="80" height="19" rx="9.5" fill="#091a16e6" :stroke="flow.color" stroke-width="0.8" stroke-opacity="0.7" />
          <text text-anchor="middle" y="3" :fill="flow.particleColor" font-size="8.5" font-family="monospace">{{ flow.badge.text }}</text>
        </g>
      </g>

      <!-- ============ ZONE 1: SOLAR PV ARRAY (Top-Left) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'solar' }" transform="translate(145, 114)" tabindex="0" role="button" aria-label="光伏发电阵列" @click="selectZone('solar')" @keydown.enter="selectZone('solar')">
        <ellipse cx="0" cy="26" rx="56" ry="20" fill="#0c211b" stroke="#2d5f4e" stroke-width="1" />
        <g v-for="i in 3" :key="i" :transform="`translate(${(i - 2) * 26}, ${(i - 2) * 5})`">
          <polygon points="-14,-6 12,-14 21,2 -5,10" fill="url(#pv-glass)" :stroke="pvPower > 50 ? '#9affc8' : '#3d6b5c'" stroke-width="1" />
          <line x1="-2" y1="-10" x2="7" y2="6" stroke="#ffffff38" stroke-width="0.8" />
          <line x1="-10" y1="-2" x2="16" y2="-10" stroke="#ffffff2b" stroke-width="0.8" />
          <polygon v-if="pvPower > 200" points="-12,-5 10,-12 18,1 -4,8" fill="#c8ffe2" opacity="0.22" class="pv-shimmer" :style="{ animationDelay: (i * 0.6) + 's' }" />
        </g>
        <g transform="translate(0, -40)" class="node-tag">
          <rect x="-78" y="-22" width="156" height="44" rx="8" fill="#0b1f1ae8" :stroke="activeZone === 'solar' ? '#95f9c3' : '#2e6150'" />
          <text x="-66" y="-5" fill="#89bca8" font-size="9.5" letter-spacing="1">SOLAR · 光伏阵列</text>
          <text x="-66" y="13" fill="#ebfff2" font-size="16" font-family="monospace" font-weight="600">{{ fmt(pvPower, 0) }}<tspan font-size="9.5" fill="#93c4ae"> kW</tspan></text>
          <circle cx="64" cy="-8" r="3.5" :fill="pvPower > 50 ? '#8ef5b3' : '#4a685e'" />
        </g>
      </g>

      <!-- ============ ZONE 2: WIND TURBINE MATRIX (Mid-Left) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'wind' }" transform="translate(108, 240)" tabindex="0" role="button" aria-label="分布式风电" @click="selectZone('wind')" @keydown.enter="selectZone('wind')">
        <ellipse cx="0" cy="24" rx="48" ry="17" fill="#0c211b" stroke="#2d5f4e" stroke-width="1" />
        <!-- Animated wind stream lines when wind > 80 kW -->
        <g v-if="windPower > 80" stroke="#76f5ea" stroke-width="1" stroke-linecap="round" opacity="0.45" class="wind-streams">
          <path d="M -52 -18 Q -34 -22 -18 -17" fill="none" />
          <path d="M -56 -4 Q -36 -8 -22 -3" fill="none" />
        </g>
        <g v-for="(tx, ti) in [-17, 17]" :key="ti" :transform="`translate(${tx}, ${ti * 6})`">
          <ellipse cx="3" cy="19" rx="7" ry="2.5" fill="#06120f" opacity="0.6" />
          <line x1="0" y1="18" x2="0" y2="-24" stroke="#a8d8cd" stroke-width="2.3" />
          <g transform="translate(0, -24)">
            <g class="turbine-rotor" :style="{ animationDuration: turbineDuration }">
              <path d="M 0 0 L -2.2 -19 L 2.2 -16 Z" fill="#d4fff5" />
              <path d="M 0 0 L 17 8.5 L 13.5 11.5 Z" fill="#a8f0e0" />
              <path d="M 0 0 L -16 9.5 L -17 5 Z" fill="#7ce3d4" />
            </g>
            <circle r="2.8" fill="#e6fff9" />
          </g>
        </g>
        <g transform="translate(4, 58)" class="node-tag">
          <rect x="-78" y="-20" width="156" height="42" rx="8" fill="#0b1f1ae8" :stroke="activeZone === 'wind' ? '#70f0e8' : '#2e6150'" />
          <text x="-66" y="-4" fill="#89beb9" font-size="9.5" letter-spacing="1">WIND · 分布式风电</text>
          <text x="-66" y="13" fill="#e6fffe" font-size="16" font-family="monospace" font-weight="600">{{ fmt(windPower, 0) }}<tspan font-size="9.5" fill="#89c4c0"> kW</tspan></text>
          <circle cx="64" cy="-7" r="3.5" :fill="windPower > 10 ? '#6ef2e6' : '#4a685e'" />
        </g>
      </g>

      <!-- ============ ZONE 3: BESS STORAGE BANK (Bottom-Left-Center) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'storage' }" transform="translate(292, 326)" tabindex="0" role="button" aria-label="共享储能电站" @click="selectZone('storage')" @keydown.enter="selectZone('storage')">
        <ellipse cx="0" cy="18" rx="52" ry="16" fill="#0c211b" stroke="#2d5f4e" stroke-width="1" />
        <polygon points="-26,-19 0,-30 26,-19 0,-8" fill="#3d7362" stroke="#75d9b6" stroke-width="0.9" />
        <polygon points="-26,-19 0,-8 0,18 -26,7" fill="#133029" stroke="#3c7363" stroke-width="0.9" />
        <polygon points="0,-8 26,-19 26,7 0,18" fill="#0e251f" stroke="#325b4f" stroke-width="0.9" />
        <!-- Animated liquid SOC bar -->
        <rect x="-20" :y="9 - socFillPx" width="13" :height="socFillPx" rx="2" fill="url(#soc-liquid)" filter="url(#glow-emerald)" class="soc-bar-anim" />
        <rect x="-20" y="-13" width="13" height="22" rx="2" fill="none" stroke="#96e6ca" stroke-width="0.9" />
        <text x="12" y="3" text-anchor="middle" fill="#dcffe8" font-size="8.5" font-family="monospace" font-weight="600">{{ fmt(socPct, 0) }}%</text>

        <g transform="translate(0, 48)" class="node-tag">
          <rect x="-90" y="-20" width="180" height="44" rx="8" fill="#0b1f1ae8" :stroke="activeZone === 'storage' ? '#a5f58a' : '#2e6150'" />
          <text x="-78" y="-4" fill="#92bd9f" font-size="9.5" letter-spacing="1">BESS · 储能 {{ storageStateLabel }}</text>
          <text x="-78" y="14" fill="#ebffe0" font-size="15" font-family="monospace" font-weight="600">
            {{ storageNet >= 0 ? '+' : '' }}{{ fmt(storageNet, 0) }}<tspan font-size="9" fill="#9ac29a"> kW</tspan>
            <tspan dx="6" font-size="10" :fill="socColor">SOC {{ fmt(socPct, 1) }}%</tspan>
          </text>
        </g>
      </g>

      <!-- ============ ZONE 4: GRID SUBSTATION (Top-Right) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'grid' }" transform="translate(756, 114)" tabindex="0" role="button" aria-label="主电网并网点" @click="selectZone('grid')" @keydown.enter="selectZone('grid')">
        <ellipse cx="0" cy="26" rx="52" ry="18" fill="#0c211b" stroke="#2d5f4e" stroke-width="1" />
        <path d="M -15 20 L 0 -25 L 15 20 M -19 -4 L 19 -4 M -12 -15 L 12 -15 M -9 6 L 9 6" fill="none" :stroke="gridNet > 0 ? '#f6c478' : '#7cf0be'" stroke-width="1.9" stroke-linecap="round" />
        <circle cx="0" cy="-25" r="4.5" :fill="gridNet > 0 ? '#ffd58a' : '#8affcb'" :filter="gridNet > 0 ? 'url(#glow-amber)' : 'url(#glow-emerald)'" class="beacon-pulse" />
        <g transform="translate(0, -40)" class="node-tag">
          <rect x="-86" y="-22" width="172" height="44" rx="8" fill="#0b1f1ae8" :stroke="activeZone === 'grid' ? '#f4c078' : '#2e6150'" />
          <text x="-74" y="-5" fill="#c4ae8a" font-size="9.5" letter-spacing="1">GRID · {{ gridNet >= 0 ? '市电购入' : '余电上网' }}</text>
          <text x="-74" y="13" :fill="gridNet >= 0 ? '#ffe7c2' : '#c6ffe5'" font-size="16" font-family="monospace" font-weight="600">{{ fmt(Math.abs(gridNet), 0) }}<tspan font-size="9.5" fill="#9fb5a9"> kW</tspan></text>
          <circle cx="72" cy="-8" r="3.5" :fill="gridNet > gridLimit * 0.8 ? '#ff8b72' : gridNet > 0 ? '#f4c078' : '#7cf0be'" />
        </g>
      </g>

      <!-- ============ ZONE 5: ZERO-CARBON CAMPUS CORE (Center) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'load' }" transform="translate(450, 204)" tabindex="0" role="button" aria-label="青屿零碳制造核心微网" @click="selectZone('load')" @keydown.enter="selectZone('load')">
        <!-- Left factory wing -->
        <polygon points="-112,-18 -60,-42 -28,-28 -80,-4" fill="#468168" />
        <polygon points="-112,-18 -80,-4 -80,46 -112,32" fill="url(#tower-front)" />
        <polygon points="-80,-4 -28,-28 -28,22 -80,46" fill="url(#tower-side)" />
        <!-- Central smart campus tower -->
        <polygon points="-46,-70 0,-91 46,-70 0,-49" fill="#63b08c" stroke="#a6f2cc" stroke-width="0.9" />
        <polygon points="-46,-70 0,-49 0,34 -46,13" fill="url(#tower-front)" stroke="#40846b" stroke-width="0.7" />
        <polygon points="0,-49 46,-70 46,13 0,34" fill="url(#tower-side)" stroke="#2e604f" stroke-width="0.7" />
        <!-- Animated glowing floor windows -->
        <g :stroke="loadGlowColor" stroke-width="2.6" stroke-linecap="round" opacity="0.86">
          <path d="M -35 -46 L -10 -34 M -35 -30 L -10 -18 M -35 -14 L -10 -2 M -35 2 L -10 14" />
          <path d="M 10 -34 L 35 -46 M 10 -18 L 35 -30 M 10 -2 L 35 -14" opacity="0.68" />
        </g>
        <!-- Right R&D wing -->
        <polygon points="50,-22 88,-39 120,-24 82,-7" fill="#51876b" />
        <polygon points="50,-22 82,-7 82,36 50,21" fill="url(#tower-front)" />
        <polygon points="82,-7 120,-24 120,19 82,36" fill="url(#tower-side)" />
        <!-- Core Energy Balance Pulse Ring -->
        <ellipse cx="0" cy="49" rx="24" ry="10" fill="none" stroke="#8ff5ba" stroke-width="1.6" class="core-ring" />
        <circle cx="0" cy="49" r="4.2" fill="#c0ff9e" filter="url(#glow-emerald)" />
        <text x="0" y="74" text-anchor="middle" fill="#c4f2da" font-size="11" letter-spacing="3" font-weight="500">青屿 · 零碳微网中枢</text>
        <text x="0" y="90" text-anchor="middle" fill="#89bba6" font-size="9.5" font-family="monospace">负荷 {{ fmt(loadPower, 0) }} kW · 绿电 {{ fmt(greenSharePct, 0) }}%</text>
      </g>

      <!-- ============ AI-NATIVE HOVERING AGENT ROBOTS ON DIGITAL TWIN ============ -->
      <!-- 1. Chief Dispatch Bot hovering over Campus Core with Holographic Scan Cone -->
      <g class="twin-bot" transform="translate(450, 92)" @click="$emit('ask-ai', '请作为中枢调度 Agent 汇报当前时刻园区源网荷储实时平衡与最优策略')">
        <g class="bot-bob-1">
          <polygon points="0,12 -36,68 36,68" fill="#6ef3b8" opacity="0.1" class="scan-cone" />
          <line x1="0" y1="-15" x2="0" y2="-21" stroke="#85ffc6" stroke-width="1.6" />
          <circle cx="0" cy="-22" r="2.6" fill="#a8ffda" filter="url(#glow-emerald)" class="beacon-pulse" />
          <rect x="-16" y="-14" width="32" height="24" rx="8" fill="#133d33" stroke="#7cf5be" stroke-width="1.5" filter="url(#glow-emerald)" />
          <rect x="-11" y="-8" width="22" height="11" rx="4" fill="#071916" />
          <circle cx="-4.5" cy="-2.5" r="2.4" fill="#9effd6" class="bot-eye-blink" />
          <circle cx="4.5" cy="-2.5" r="2.4" fill="#9effd6" class="bot-eye-blink" />
          <rect x="20" y="-14" width="88" height="20" rx="10" fill="#091f1ae8" stroke="#62d9a4" stroke-width="0.9" />
          <text x="64" y="-1" text-anchor="middle" fill="#c9ffe4" font-size="8.5" font-family="monospace">AI 调度 · 在线</text>
        </g>
      </g>

      <!-- 2. BMS Guard Bot hovering next to Storage -->
      <g class="twin-bot" transform="translate(224, 304)" @click="$emit('ask-ai', '诊断储能 BMS 温升、SOC 与循环寿命健康状况')">
        <g class="bot-bob-2">
          <line x1="12" y1="6" x2="40" y2="14" stroke="#75f0c8" stroke-width="1" stroke-dasharray="3 3" opacity="0.7" />
          <rect x="-12" y="-10" width="24" height="19" rx="6" fill="#143a35" stroke="#8ef59c" stroke-width="1.3" />
          <rect x="-8" y="-5" width="16" height="8" rx="3" fill="#071815" />
          <circle cx="-3.5" cy="-1" r="1.9" fill="#baffb0" class="bot-eye-blink" />
          <circle cx="3.5" cy="-1" r="1.9" fill="#baffb0" class="bot-eye-blink" />
          <text x="0" y="-15" text-anchor="middle" fill="#b4f5ba" font-size="8" font-family="monospace">BMS Bot</text>
        </g>
      </g>

      <!-- 3. AIDC Compute-Power Bot hovering above AIDC Hall -->
      <g class="twin-bot" transform="translate(744, 244)" @click="$emit('ask-ai', '评估 AIDC 智算中心通过 Checkpoint 平移与 GPU DVFS 降频的算电协同效益')">
        <g class="bot-bob-3">
          <polygon points="0,10 -24,36 24,36" fill="#5ce1ff" opacity="0.11" class="scan-cone" />
          <rect x="-12" y="-10" width="24" height="19" rx="6" fill="#13384a" stroke="#66e5ff" stroke-width="1.3" filter="url(#glow-cyan)" />
          <rect x="-8" y="-5" width="16" height="8" rx="3" fill="#061720" />
          <circle cx="-3.5" cy="-1" r="1.9" :fill="isPeakPrice ? '#ffd67a' : '#8ef5ff'" class="bot-eye-blink" />
          <circle cx="3.5" cy="-1" r="1.9" :fill="isPeakPrice ? '#ffd67a' : '#8ef5ff'" class="bot-eye-blink" />
          <text x="0" y="-15" text-anchor="middle" fill="#99efff" font-size="8" font-family="monospace">算电 Bot</text>
        </g>
      </g>

      <!-- 4. Physics Guardrail Sentinel Bot beside Grid Substation -->
      <g class="twin-bot" transform="translate(824, 152)" @click="$emit('ask-ai', '核查当前主电网并网容量裕度与三道物理安全护栏状态')">
        <g class="bot-bob-2">
          <line x1="-12" y1="-4" x2="-48" y2="-24" :stroke="gridNet > gridLimit * 0.8 ? '#ffae70' : '#7ef2c0'" stroke-width="1" stroke-dasharray="3 3" opacity="0.7" />
          <rect x="-12" y="-10" width="24" height="19" rx="6" fill="#2e2418" :stroke="gridNet > gridLimit * 0.8 ? '#ffae70' : '#f2cc7e'" stroke-width="1.3" />
          <rect x="-8" y="-5" width="16" height="8" rx="3" fill="#16100a" />
          <circle cx="-3.5" cy="-1" r="1.9" fill="#ffe19e" class="bot-eye-blink" />
          <circle cx="3.5" cy="-1" r="1.9" fill="#ffe19e" class="bot-eye-blink" />
          <text x="0" y="21" text-anchor="middle" fill="#f5d590" font-size="8" font-family="monospace">护栏哨兵</text>
        </g>
      </g>

      <!-- ============ ZONE 6: AIDC COMPUTE-POWER SYNERGY CENTER (Bottom-Right) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'aidc' }" transform="translate(744, 304)" tabindex="0" role="button" aria-label="AIDC 智算中心算电协同" @click="selectZone('aidc')" @keydown.enter="selectZone('aidc')">
        <ellipse cx="0" cy="22" rx="58" ry="19" fill="#0b1f26" stroke="#2d6678" stroke-width="1" />
        <!-- Isometric AI Data Center Hall -->
        <polygon points="-34,-14 0,-28 34,-14 0,0" fill="#3a8aa0" stroke="#7de8ff" stroke-width="0.9" />
        <polygon points="-34,-14 0,0 0,24 -34,10" fill="url(#aidc-front)" stroke="#2c6f82" stroke-width="0.8" />
        <polygon points="0,0 34,-14 34,10 0,24" fill="#0c2630" stroke="#225566" stroke-width="0.8" />
        <!-- Blinking GPU Server Rack LEDs -->
        <g class="rack-leds">
          <circle cx="-24" cy="-3" r="1.8" fill="#70f5ff" class="led-blink" />
          <circle cx="-16" cy="0.5" r="1.8" fill="#85ffb8" class="led-blink" style="animation-delay:0.4s" />
          <circle cx="-8" cy="4" r="1.8" fill="#70f5ff" class="led-blink" style="animation-delay:0.8s" />
          <circle cx="-24" cy="5" r="1.8" :fill="isPeakPrice ? '#ffd070' : '#85ffb8'" class="led-blink" style="animation-delay:0.2s" />
          <circle cx="-16" cy="8.5" r="1.8" fill="#70f5ff" class="led-blink" style="animation-delay:0.6s" />
          <circle cx="-8" cy="12" r="1.8" :fill="isPeakPrice ? '#ffd070' : '#85ffb8'" class="led-blink" style="animation-delay:1s" />
        </g>

        <g transform="translate(0, 56)" class="node-tag">
          <rect x="-98" y="-22" width="196" height="46" rx="8" fill="#0a1d24eb" :stroke="activeZone === 'aidc' ? '#70e8ff' : '#2d6475'" />
          <text x="-86" y="-5" fill="#84c8dc" font-size="9.5" letter-spacing="1">AIDC · 智算算电协同</text>
          <text x="-86" y="14" fill="#e4faff" font-size="14" font-family="monospace" font-weight="600">
            {{ fmt(aidcLiveKw, 0) }}<tspan font-size="9" fill="#8bc2d1"> kW</tspan>
            <tspan dx="6" font-size="9.5" :fill="isPeakPrice ? '#ffd680' : '#7cf5c4'">{{ isPeakPrice ? 'DVFS降频/平移' : '绿电满载训练' }}</tspan>
          </text>
        </g>
      </g>

      <!-- ============ ZONE 7: ECO-WATER & GREEN H2 LOOP (Bottom-Center-Right) ============ -->
      <g class="twin-zone" :class="{ selected: activeZone === 'water_h2' }" transform="translate(524, 332)" tabindex="0" role="button" aria-label="智慧水务回用与绿氢耦合站" @click="selectZone('water_h2')" @keydown.enter="selectZone('water_h2')">
        <ellipse cx="0" cy="14" rx="48" ry="15" fill="#091f22" stroke="#2b6668" stroke-width="1" />
        <!-- Isometric Clarifier Water Basin with Ripples -->
        <ellipse cx="-14" cy="6" rx="18" ry="8" fill="#134e54" stroke="#64e8e0" stroke-width="1" />
        <ellipse cx="-14" cy="6" rx="10" ry="4.2" fill="none" stroke="#a6fff8" stroke-width="0.9" class="core-ring" />
        <!-- Green Hydrogen PEM Electrolyzer Dome -->
        <rect x="8" y="-8" width="18" height="16" rx="4" fill="#1b5c50" stroke="#7ef5c4" stroke-width="0.9" />
        <text x="17" y="3" text-anchor="middle" fill="#dcfff0" font-size="7.5" font-family="monospace" font-weight="600">H₂</text>
        <g transform="translate(0, 44)" class="node-tag">
          <rect x="-82" y="-19" width="164" height="40" rx="8" fill="#091e20eb" :stroke="activeZone === 'water_h2' ? '#6ef2e6' : '#2b5e60'" />
          <text x="-70" y="-4" fill="#88c9c4" font-size="9" letter-spacing="1">WATER & H₂ · 水氢循环</text>
          <text x="-70" y="12" fill="#e6fffc" font-size="13" font-family="monospace" font-weight="600">
            回用 {{ fmt(waterReusePct, 0) }}% · 制氢 {{ fmt(h2RateKg, 1) }}kg/h
          </text>
        </g>
      </g>
    </svg>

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
})
defineEmits(['ask-ai', 'select-hour'])

const activeZone = ref(null)
const fmt = (n, d = 1) => Number.isFinite(Number(n)) ? Number(n).toLocaleString('zh-CN', { minimumFractionDigits: d, maximumFractionDigits: d }) : '—'

const stars = [
  { x: 74, y: 34, r: 1.3, delay: '0s' }, { x: 168, y: 24, r: 1.0, delay: '0.8s' },
  { x: 256, y: 42, r: 1.4, delay: '1.4s' }, { x: 350, y: 20, r: 1.1, delay: '0.3s' },
  { x: 540, y: 26, r: 1.3, delay: '1.1s' }, { x: 634, y: 38, r: 1.0, delay: '0.5s' },
  { x: 724, y: 22, r: 1.5, delay: '1.7s' }, { x: 830, y: 46, r: 1.1, delay: '0.9s' },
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
  const x = 105 + clamped * 690
  const y = 76 - Math.sin(clamped * Math.PI) * 52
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
const gridLimit = computed(() => Number(props.assumptions?.grid_limit_kw || 5500))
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
  const dur = Math.max(1.0, 7.2 - (windPower.value / 1200) * 5.6)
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
    width: (1.9 + norm * 3.1).toFixed(1),
    dur: Math.max(1.05, 3.3 - norm * 2.0).toFixed(2),
    radius: (2.7 + norm * 1.8).toFixed(1),
    particles: power > 950 ? 3 : 2,
  }
}

const flows = computed(() => {
  const solarPath = 'M 198 130 Q 315 144 404 192'
  const windPath = 'M 158 242 Q 280 232 396 212'
  const storagePath = chargeKw.value > 1
    ? 'M 424 248 Q 354 274 316 312'
    : 'M 316 312 Q 354 274 424 248'
  const gridPath = gridExport.value > 1
    ? 'M 502 192 Q 620 148 708 126'
    : 'M 708 126 Q 620 148 502 192'
  const aidcPowerPath = 'M 510 226 Q 618 256 704 294'
  // Warm liquid-cooling waste heat return conduit from AIDC -> Campus
  const aidcHeatPath = 'M 704 312 Q 608 294 504 242'

  return [
    flowSpec('solar', solarPath, pvPower.value, '#8ef5a8', '#e8ffde', { x: 292, y: 152, text: `PV ${fmt(pvPower.value, 0)}kW` }),
    flowSpec('wind', windPath, windPower.value, '#5de5dc', '#d8fffc', { x: 266, y: 230, text: `风 ${fmt(windPower.value, 0)}kW` }, 'url(#glow-cyan)'),
    flowSpec(
      'storage',
      storagePath,
      Math.max(chargeKw.value, dischargeKw.value),
      chargeKw.value > 1 ? '#57d4f2' : '#b7f279',
      chargeKw.value > 1 ? '#d8f8ff' : '#efffcc',
      { x: 358, y: 280, text: (chargeKw.value > 1 ? '充 ' : '放 ') + fmt(Math.max(chargeKw.value, dischargeKw.value), 0) + 'kW' },
    ),
    flowSpec(
      'grid',
      gridPath,
      Math.max(gridImport.value, gridExport.value),
      gridExport.value > 1 ? '#64f0b4' : '#f2b86d',
      gridExport.value > 1 ? '#d8ffec' : '#ffeacc',
      { x: 616, y: 152, text: (gridExport.value > 1 ? '上网 ' : '购电 ') + fmt(Math.max(gridImport.value, gridExport.value), 0) + 'kW' },
      gridExport.value > 1 ? 'url(#glow-emerald)' : 'url(#glow-amber)',
    ),
    flowSpec('aidc_power', aidcPowerPath, aidcLiveKw.value, '#5ad6f5', '#dcf9ff', { x: 622, y: 254, text: `算力 ${fmt(aidcLiveKw.value, 0)}kW` }, 'url(#glow-cyan)'),
    flowSpec('aidc_heat', aidcHeatPath, aidcBaseKw.value * 0.68, '#f59c6c', '#ffe2cf', { x: 595, y: 294, text: '液冷余热回收' }, 'url(#glow-amber)', true),
    flowSpec('water_h2', 'M 468 252 Q 496 292 518 320', 180 + Math.min(gridExport.value, 500), '#5ef2dc', '#dcfff9', null, 'url(#glow-cyan)'),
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
      code: 'ZONE 01 / DISTRIBUTED PV',
      title: '屋顶分布式光伏阵列',
      aiPrompt: '分析今日光伏出力曲线与绿电就地消纳率，如何减少余电外送？',
      metrics: [
        { label: '当前出力', value: `${fmt(pvPower.value, 1)} kW` },
        { label: '占负荷比例', value: `${fmt(loadPower.value ? pvPower.value / loadPower.value * 100 : 0, 1)}%` },
        { label: '消纳优先级', value: pvPower.value > 1 ? '全额优先直供微网' : '夜间休眠待机' },
      ],
      note: '屋顶分布式光伏与绿电直连通道构成零碳园区主力清洁电源，按 910 号文电力等价值口径折算直接拉低单位能耗碳排放。',
    },
    wind: {
      code: 'ZONE 02 / WIND MATRIX',
      title: '园区分布式风电矩阵',
      aiPrompt: '分析今日风电与光伏的昼夜互补特性，以及对 24/7 CFE 绿电匹配度的贡献',
      metrics: [
        { label: '当前出力', value: `${fmt(windPower.value, 1)} kW` },
        { label: '运行工况', value: isNight.value ? '夜间主力绿电支撑' : '风光互补并网' },
        { label: '叶片转速周期', value: windPower.value > 10 ? turbineDuration.value : '低风速待机' },
      ],
      note: '分散式风电在夜间无光时段持续提供零碳电力，显著提升园区 24/7 小时级绿电匹配度 (CFE)。',
    },
    storage: {
      code: 'ZONE 03 / BESS & BMS HEALTH',
      title: '共享电化学储能电站与 BMS 健康监测',
      aiPrompt: '诊断今日储能电站的充放电效率、BMS温升寿命影响，以及 LP-MPC 相对启发式多省多少钱？',
      metrics: [
        { label: '当前功率 / SOC', value: `${storageNet.value >= 0 ? '+' : ''}${fmt(storageNet.value, 0)} kW · ${fmt(socPct.value, 1)}%` },
        { label: '日等效循环 / 峰值倍率', value: `${fmt(props.bmsHealth?.efc_daily || 0, 2)} EFC · ${fmt(props.bmsHealth?.peak_c_rate || 0, 2)}C` },
        { label: 'BMS 估算最高温升', value: `${fmt(props.bmsHealth?.est_peak_temp_c || 27, 1)}°C (${props.bmsHealth?.status || '优良'})` },
      ],
      note: '融合电芯倍率焦耳热 ΔT ∝ I²R 与循环老化成本，严禁峰谷套利与 VPP 备用同容量重复算账；期末严格回归 50% SOC。',
    },
    grid: {
      code: 'ZONE 04 / 110kV GRID SUBSTATION',
      title: '主电网并网联络点与影子电价监测',
      aiPrompt: '分析今日购电峰值时段、并网接入裕度与不确定性鲁棒 LP-MPC 的削峰效果',
      metrics: [
        { label: '净联络功率', value: gridNet.value >= 0 ? `购入 ${fmt(gridImport.value, 1)} kW` : `外送 ${fmt(gridExport.value, 1)} kW` },
        { label: '当前分时电价', value: `${fmt(s.price_cny_kwh, 2)} 元/kWh` },
        { label: '并网容量裕度', value: `${fmt(Math.max(0, gridLimit.value - gridImport.value), 0)} kW` },
      ],
      note: '风险复核 Agent 结合三道物理护栏实时监测并网红线，开启不确定性鲁棒优化后可额外预留 8% 裕度抵御 P90 净负荷尖峰。',
    },
    load: {
      code: 'ZONE 05 / ZERO-CARBON MICROGRID CORE',
      title: '青屿综合能源微网与零碳制造核心',
      aiPrompt: '按 910 号文核验今日是否达到国家级零碳园区标准，并解释等价值与当量值差异',
      metrics: [
        { label: '园区总负荷', value: `${fmt(loadPower.value, 1)} kW` },
        { label: '24/7 瞬时绿电匹配', value: `${fmt(greenSharePct.value, 1)}%` },
        { label: '功率平衡残差', value: `${fmt(Math.abs(s.balance_error_kw || 0), 4)} kW` },
      ],
      note: '满足严格物理守恒：光伏 + 风电 + 购电 + 放电 = 负荷 + 充电 + 外送；所有优化建议仅在影子模式下供人工复核。',
    },
    aidc: {
      code: 'ZONE 06 / AIDC COMPUTE-POWER SYNERGY',
      title: '智算中心 · 算电协同与液冷余热耦合节点',
      aiPrompt: '评估园区 800kW 智算中心通过 Checkpoint 平移、GPU DVFS 降频和液冷余热的算电协同效益',
      metrics: [
        { label: '当前智算功耗 (PUE 1.2)', value: `${fmt(aidcLiveKw.value, 0)} kW (${isPeakPrice.value ? '峰段降频响应' : '绿电满载'})` },
        { label: '协同日降本 / 减碳', value: `${fmt(props.aidcSynergy?.total_saving_cny || 0, 0)} 元 · ${fmt(props.aidcSynergy?.total_carbon_saving_kg || 0, 0)} kgCO₂` },
        { label: '液冷余热替代天然气', value: `${fmt(props.aidcSynergy?.liquid_heat_recovery?.gas_displaced_m3 || 0, 0)} m³/日` },
      ],
      note: '离线大模型训练通过 Checkpoint 异步快照平移至谷电/绿电窗口，在线负载在电价高峰启用 GPU DVFS 温和降频（P ∝ V²f），液冷余热回灌园区供热管网。',
    },
    water_h2: {
      code: 'ZONE 07 / WATER REUSE & PEM H2',
      title: '工业废水资源化与 PEM 余电制氢耦合站',
      aiPrompt: '诊断园区工业水务中水回用率、厌氧产沼与午间余电 PEM 制氢潜力',
      metrics: [
        { label: '瞬时总用水 / 回用率', value: `${fmt(s.water_m3 || 0, 1)} m³/h · ${fmt(waterReusePct.value, 1)}%` },
        { label: 'PEM 绿电消纳产氢', value: `${fmt(h2RateKg.value, 2)} kgH₂/h` },
        { label: '水电碳协同状态', value: h2RateKg.value > 0.1 ? '余电制氢激活' : '中水闭环运行' },
      ],
      note: '工业废水经厌氧生化处理回收甲烷沼气并实现 ≥80% 中水回用，午间新能源外送余电优先驱动 PEM 电解槽制取零碳绿氢。',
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
  background: linear-gradient(180deg, #091815 0%, #0d221c 56%, #081512 100%);
  border: 1px solid #2a5344;
  box-shadow: inset 0 1px 0 rgba(160, 245, 200, 0.12), 0 16px 36px rgba(0, 0, 0, 0.28);
  margin-top: 12px;
}
.twin-atmosphere {
  position: absolute;
  inset: 0;
  transition: background 0.8s ease;
  pointer-events: none;
}
.twin-grid-floor {
  position: absolute;
  inset: 18% 3% 4%;
  transform: perspective(440px) rotateX(50deg);
  background-image:
    linear-gradient(rgba(96, 214, 164, 0.11) 1px, transparent 1px),
    linear-gradient(90deg, rgba(96, 214, 164, 0.11) 1px, transparent 1px);
  background-size: 32px 32px;
  mask-image: radial-gradient(ellipse at center, #000 34%, transparent 78%);
  pointer-events: none;
}
.twin-scanline {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent 0%, rgba(110, 243, 184, 0.04) 50%, transparent 100%);
  background-size: 100% 240%;
  animation: scanSweep 9s linear infinite;
  pointer-events: none;
}
@keyframes scanSweep {
  0% { background-position: 0 -100%; }
  100% { background-position: 0 200%; }
}
.twin-hud-top {
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 12px 14px 0;
}
.hud-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 10px;
  color: #acd0be;
  background: rgba(9, 25, 21, 0.82);
  border: 1px solid rgba(82, 152, 122, 0.45);
  backdrop-filter: blur(10px);
  padding: 4px 10px;
  border-radius: 999px;
}
.hud-chip b { color: #eafff0; font-family: monospace; font-weight: 600; }
.text-amber { color: #ffd685 !important; }
.hud-dot { width: 6px; height: 6px; border-radius: 50%; background: #7df2b2; box-shadow: 0 0 8px #7df2b2; }
.hud-dot.mint { background: #5ef2d6; box-shadow: 0 0 8px #5ef2d6; }
.hud-dot.warn { background: #ff9c6e; box-shadow: 0 0 8px #ff9c6e; }

.twin-svg { position: relative; z-index: 1; display: block; width: 100%; min-height: 310px; }
.twin-zone { cursor: pointer; outline: none; transition: filter 0.22s ease; }
.twin-zone:hover, .twin-zone.selected { filter: drop-shadow(0 0 12px rgba(132, 248, 192, 0.42)); }
.twin-zone:focus-visible rect { stroke: #ffffff; stroke-width: 2; }

.turbine-rotor { animation: spinTurbine 3.2s linear infinite; transform-box: fill-box; transform-origin: center; }
.sun-rays { animation: spinTurbine 28s linear infinite; transform-box: fill-box; transform-origin: center; }
.core-ring { animation: corePulse 2.3s ease-out infinite; transform-box: fill-box; transform-origin: center; }
.radar-wave { animation: radarPulse 4.2s ease-out infinite; transform-box: fill-box; transform-origin: center; }
.pv-shimmer { animation: shimmerFade 2.6s ease-in-out infinite alternate; }
.star-twinkle { animation: starBlink 2.8s ease-in-out infinite alternate; }
.led-blink { animation: ledPulse 1.5s ease-in-out infinite alternate; }
.beacon-pulse { animation: ledPulse 1.8s ease-in-out infinite alternate; }
.celestial-body { transition: transform 0.65s cubic-bezier(0.22, 1, 0.36, 1); }
.soc-bar-anim { transition: y 0.5s ease, height 0.5s ease; }
.twin-bot { cursor: pointer; }
.twin-bot:hover { filter: drop-shadow(0 0 11px rgba(120, 248, 198, 0.72)); }
.bot-bob-1 { animation: botBob 3.2s ease-in-out infinite; }
.bot-bob-2 { animation: botBob 3.8s ease-in-out infinite 0.7s; }
.bot-bob-3 { animation: botBob 2.9s ease-in-out infinite 1.2s; }
.scan-cone { animation: shimmerFade 2.2s ease-in-out infinite alternate; }
.bot-eye-blink { transform-box: fill-box; transform-origin: center; animation: twinBlink 4.4s ease-in-out infinite; }

@keyframes botBob { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-4.5px); } }
@keyframes twinBlink { 0%, 92%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.15); } }

@keyframes spinTurbine { to { transform: rotate(360deg); } }
@keyframes corePulse { 0% { transform: scale(0.85); opacity: 0.92; } 100% { transform: scale(1.72); opacity: 0; } }
@keyframes radarPulse { 0% { transform: scale(0.68); opacity: 0.45; } 100% { transform: scale(1.22); opacity: 0; } }
@keyframes shimmerFade { from { opacity: 0.06; } to { opacity: 0.34; } }
@keyframes starBlink { from { opacity: 0.25; } to { opacity: 0.92; } }
@keyframes ledPulse { from { opacity: 0.35; } to { opacity: 1; } }

.zone-inspector {
  position: relative;
  z-index: 2;
  margin: 0 14px 14px;
  padding: 14px 16px;
  border-radius: 10px;
  background: rgba(9, 24, 20, 0.92);
  border: 1px solid rgba(116, 224, 174, 0.45);
  backdrop-filter: blur(14px);
  animation: inspectorIn 0.22s ease-out;
}
@keyframes inspectorIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
.zone-inspector-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.zone-inspector-head h4 { margin: 4px 0 0; font-size: 13.5px; color: #ebfff2; font-weight: 500; }
.inspector-actions { display: flex; align-items: center; gap: 10px; }
.zone-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 12px 0 10px; }
.zone-metrics > div { background: rgba(18, 45, 36, 0.62); border: 1px solid rgba(68, 126, 100, 0.4); border-radius: 8px; padding: 8px 10px; }
.zone-metrics span { display: block; font-size: 9.5px; color: #8ab49f; }
.zone-metrics b { display: block; margin-top: 4px; font-size: 12px; color: #e2fceb; font-family: monospace; }
.zone-note { margin: 0; font-size: 11px; line-height: 1.75; color: #9abca9; }
.tariff-spectrum {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: repeat(24, minmax(0, 1fr));
  gap: 3px;
  padding: 2px 14px 12px;
}
.tariff-tick {
  border: 0;
  background: none;
  padding: 2px 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.tariff-tick i {
  display: block;
  width: 100%;
  height: 5px;
  border-radius: 3px;
  opacity: 0.48;
  transition: all 0.18s;
}
.tariff-tick.valley i { background: #38bdf8; }
.tariff-tick.flat i { background: #4ade80; }
.tariff-tick.peak i { background: #fbbf24; }
.tariff-tick.active i { height: 8px; opacity: 1; box-shadow: 0 0 10px currentColor; }
.tariff-tick span { font-size: 8.5px; font-family: monospace; color: #7fa896; }
.tariff-tick.active span { color: #ecfff4; font-weight: 600; }
@media (max-width: 720px) { .zone-metrics { grid-template-columns: 1fr; } }
@media (prefers-reduced-motion: reduce) {
  .turbine-rotor, .sun-rays, .core-ring, .radar-wave, .pv-shimmer, .star-twinkle, .led-blink, .beacon-pulse, .twin-scanline { animation: none !important; }
}
</style>
