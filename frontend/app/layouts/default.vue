<template>
  <div>
    <header
      style="
        border-bottom: 1px solid #2f3336;
        padding: 0.75rem 1.5rem;
        display: flex;
        gap: 1.25rem;
        align-items: center;
      "
    >
      <strong style="font-size: 1.1rem">AI Quant</strong>
      <nav style="display: flex; gap: 1rem; flex-wrap: wrap">
        <NuxtLink to="/">仪表盘</NuxtLink>
        <NuxtLink to="/strategies">策略</NuxtLink>
        <NuxtLink to="/decisions">决策</NuxtLink>
        <NuxtLink to="/orders">订单</NuxtLink>
        <NuxtLink to="/settings">设置</NuxtLink>
        <NuxtLink to="/backtest">回测</NuxtLink>
      </nav>
    </header>
    <main style="padding: 1.5rem; max-width: 1100px; margin: 0 auto">
      <slot />
    </main>
  </div>
</template>
