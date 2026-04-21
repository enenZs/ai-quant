<template>
  <div class="app-root">
    <NuxtRouteAnnouncer />
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
  </div>
</template>

<style>
html,
body {
  margin: 0;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background: #0f1419;
  color: #e7e9ea;
}
a {
  color: #1d9bf0;
  text-decoration: none;
}
a:hover {
  text-decoration: underline;
}
.app-root {
  min-height: 100vh;
}
.card {
  background: #16181c;
  border: 1px solid #2f3336;
  border-radius: 12px;
  padding: 1rem;
  margin-bottom: 1rem;
}
.btn {
  background: #1d9bf0;
  color: #fff;
  border: none;
  padding: 0.5rem 1rem;
  border-radius: 9999px;
  cursor: pointer;
  font-weight: 600;
}
.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
input,
textarea,
select {
  width: 100%;
  padding: 0.5rem;
  border-radius: 8px;
  border: 1px solid #2f3336;
  background: #0f1419;
  color: #e7e9ea;
  box-sizing: border-box;
}
label {
  display: block;
  margin: 0.5rem 0 0.25rem;
  font-size: 0.85rem;
  color: #8b98a5;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}
th,
td {
  text-align: left;
  padding: 0.5rem;
  border-bottom: 1px solid #2f3336;
}
.muted {
  color: #8b98a5;
  font-size: 0.85rem;
}
.err {
  color: #f4212e;
}
.ok {
  color: #00ba7c;
}
</style>
