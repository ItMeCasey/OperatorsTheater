#!/usr/bin/env python3
r"""Fails when a mod's source does something Barely Core already provides.

Why: agents porting a mod to a new version or loader tend to rewrite things (networking, storage, registration, config, screens)
against the loader's own API instead of using Barely Core, which defeats the point of Core. This check names every such line and the
Core class to use instead.

Usage (from the mod's repo root):   python scripts/check_core_usage.py
Exit code 1 on any error. Warnings never fail the run. A mod with no Barely Core import at all has not adopted Core and passes
(--strict makes that an error, for a mod that must use Core, such as a port of one that did).

A line that really must use the loader directly carries a comment on that line or the line above:
    // core-bypass: <why Core cannot do this>
Whole files or folders can be listed in core-usage.allow (one per line: <path glob> <rule id> <reason>).
Core gaps belong in Core first: add it there, release Core, bump the mod's required Core version.

Source of truth: Mod-Playbook\core-usage\check_core_usage.py. Copy it into the mod's scripts folder; do not fork it.
"""
import fnmatch
import os
import re
import sys

# (rule id, severity, regex on a source line, what Core provides)
RULES = [
    ('network', 'error',
     r'net\.neoforged\.neoforge\.network|net\.minecraftforge\.network|net\.fabricmc\.fabric\.api\.networking|\bSimpleChannel\b|\bCustomPacketPayload\b|\bRegisterPayloadHandlersEvent\b|\bPayloadRegistrar\b|\bClientPlayNetworking\b|\bServerPlayNetworking\b',
     'BarelyCorePayloads (client and server packets on every loader and version)'),
    ('storage', 'error',
     r'net\.neoforged\.neoforge\.(capabilities|items\.IItemHandler|items\.ItemStackHandler|fluids\.capability|energy)|net\.minecraftforge\.(common\.capabilities|items\.IItemHandler|items\.ItemStackHandler|fluids\.capability|energy)|net\.fabricmc\.fabric\.api\.transfer|team\.reborn\.energy|\bIItemHandler\b|\bIFluidHandler\b|\bIEnergyStorage\b|\bBlockCapability\b|\bItemCapability\b|\bLazyOptional\b',
     'BarelyCoreStorages, BarelyCoreItemStorage, BarelyCoreFluidStorage, BarelyCoreEnergyStorage, BarelyCoreTransfers (compat package)'),
    ('registry', 'error',
     r'\bDeferredRegister\b|\bDeferredHolder\b|\bRegistryObject\b|\bRegisterEvent\b|net\.minecraftforge\.registries|net\.neoforged\.neoforge\.registries|net\.fabricmc\.fabric\.api\.object\.builder|\bFabricBlockEntityTypeBuilder\b|\bFabricItemSettings\b',
     'BarelyCoreRegistrations.register / registerAll / blockEntityType and ResourceIds'),
    ('tab', 'error',
     r'\bCreativeModeTab\.builder\b|\bFabricItemGroup\b|\bBuildCreativeModeTabContentsEvent\b|\bItemGroupEvents\b|\bCreativeModeTabEvent\b',
     'BarelyCoreTabs (creative tabs)'),
    ('fluid', 'error',
     r'\bFluidType\b|\bBaseFlowingFluid\b|\bFlowingFluid\b|\bFlowableFluid\b|\bIClientFluidTypeExtensions\b|\bFluidVariantRenderHandler\b|\bFluidRenderHandlerRegistry\b|\bRegisterClientExtensionsEvent\b',
     'BarelyCoreFluid and BarelyCoreFluids (register a fluid and its client look)'),
    ('config', 'error',
     r'\bModConfigSpec\b|\bForgeConfigSpec\b|net\.neoforged\.fml\.config|net\.minecraftforge\.fml\.config|\bModConfig\b|me\.shedaniel\.autoconfig',
     'BarelyCoreConfigs (config values)'),
    ('configscreen', 'error',
     r'\bRegisterConfigScreen\b|\bConfigScreenHandler\b|\bIConfigScreenFactory\b|\bConfigurationScreen\b|\bModMenuApi\b|\bConfigGuiHandler\b|\bAutoConfig\b|me\.shedaniel\.clothconfig2',
     'BarelyCoreClient.configScreen(modId) (the Config button of the mod list; needs Core 2026.12.4 or later); BarelyCoreClient.createConfigScreen(modId, parent) for a button of your own'),
    ('menu', 'error',
     r'\bIMenuTypeExtension\b|\bIForgeMenuType\b|\bExtendedScreenHandlerType\b|\bNetworkHooks\.openScreen\b|\bopenMenu\(.*,\s*buf\b|\bMenuScreens\.register\b|\bRegisterMenuScreensEvent\b|\bScreenRegistry\b|\bMenuType<.*>\s*\w+\s*=\s*(IForgeMenuType|IMenuTypeExtension)',
     'BarelyCoreMenu (menu with extra data, opening it, its screen registration)'),
    ('screen', 'error',
     r'\bextends\s+(AbstractContainerScreen|Screen|AbstractWidget|AbstractButton|Button|EditBox|AbstractScrollWidget|ObjectSelectionList)\b|\bnew\s+(EditBox|Checkbox|CycleButton)\s*\(|\bButton\.builder\b|\bCheckbox\.builder\b',
     'CoreContainerScreen / CoreScreen, and the widgets in api.client.widget (CoreButton, TextField, CheckBox, Dropdown, ScrollList ...)'),
    ('key', 'error',
     r'\bnew\s+KeyMapping\b|\bRegisterKeyMappingsEvent\b|\bKeyBindingHelper\b|\bKeyBinding\b',
     'BarelyCoreClient key mapping registration'),
    ('overlay', 'warning',
     r'\bRegisterGuiLayersEvent\b|\bRegisterGuiOverlaysEvent\b|\bHudRenderCallback\b|\bRenderLevelStageEvent\b|\bWorldRenderEvents\b',
     'BarelyCoreClient / BlockOverlays (HUD and block overlays) where they fit'),
    ('event', 'warning',
     r'@SubscribeEvent|@EventBusSubscriber|\bNeoForge\.EVENT_BUS\b|\bMinecraftForge\.EVENT_BUS\b|\bServerLifecycleEvents\b|\bServerTickEvents\b|\bServerPlayConnectionEvents\b|\bCommandRegistrationCallback\b|\bRegisterCommandsEvent\b|\bPlayerLoggedInEvent\b',
     'BarelyCoreEvents (commands, playerJoin, serverStarted, serverStopping, serverTick); add the event to Core if it is missing'),
]
COMPILED = [(r, s, re.compile(p), c) for r, s, p, c in RULES]
SKIP_DIRS = {'build', 'run', '.gradle', '.git', 'node_modules', 'dist', 'out', 'bin', 'runs', 'generated'}
BYPASS = re.compile(r'core-bypass:\s*\S')


def load_allow(root):
    allow = []
    path = os.path.join(root, 'core-usage.allow')
    if os.path.isfile(path):
        for raw in open(path, encoding='utf8'):
            raw = raw.strip()
            if raw and not raw.startswith('#'):
                parts = raw.split(None, 2)
                if len(parts) >= 3:
                    allow.append((parts[0].replace('\\', '/'), parts[1]))
                else:
                    print('core-usage.allow: "%s" needs a path glob, a rule id and a reason' % raw)
                    sys.exit(2)
    return allow


def java_files(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        norm = base.replace('\\', '/')
        # Only the mod's own source: src/main, src/client and so on; never tests or dev fixtures.
        if '/src/' not in norm + '/':
            continue
        if re.search(r'/src/(test|fixture|dev|gametest|testmod)(/|$)', norm + '/'):
            continue
        for f in files:
            if f.endswith('.java'):
                yield os.path.join(base, f)


def main():
    root = os.getcwd()
    allow = load_allow(root)
    errors, warnings, core_imports, files_seen = [], [], 0, 0
    for path in sorted(java_files(root)):
        rel = os.path.relpath(path, root).replace('\\', '/')
        files_seen += 1
        lines = open(path, encoding='utf8', errors='replace').read().splitlines()
        in_block = False
        for i, line in enumerate(lines):
            code = line.strip()
            if 'com.itmecasey.barelycore' in code and code.startswith('import'):
                core_imports += 1
            # Skip comments (a comment may mention a loader class); keep the bypass marker lookup on the raw lines.
            if in_block:
                if '*/' in code:
                    in_block = False
                continue
            if code.startswith('/*'):
                in_block = '*/' not in code
                continue
            if code.startswith('//') or code.startswith('*'):
                continue
            code = code.split('//')[0]
            for rule, sev, rx, core in COMPILED:
                if not rx.search(code):
                    continue
                if BYPASS.search(line) or (i > 0 and BYPASS.search(lines[i - 1])):
                    continue
                if any(rule == r and fnmatch.fnmatch(rel, g) for g, r in allow):
                    continue
                (errors if sev == 'error' else warnings).append('%s:%d [%s] %s\n      use %s' % (rel, i + 1, rule, line.strip()[:110], core))
    if files_seen and core_imports == 0:
        # A mod that has not adopted Core yet is not checked (its loader code is not a bypass). Adopt Core, then this applies.
        if '--strict' not in sys.argv:
            print('core-usage: no Barely Core import in %d source files; this mod has not adopted Core, nothing to check' % files_seen)
            sys.exit(0)
        errors.append('no Barely Core import anywhere in %d source files: the mod is not using Core at all' % files_seen)
    for w in warnings:
        print('warning ' + w)
    for e in errors:
        print('ERROR   ' + e)
    print('\ncore-usage: %d source files, %d Core imports, %d error(s), %d warning(s)' % (files_seen, core_imports, len(errors), len(warnings)))
    if errors:
        print('Fix: use the Core class named above (docs/USING.md in Barely Core). Core is only for functionality shared\n'
              'across loaders and versions: what pertains to just this mod stays in the mod with "// core-bypass: <reason>" on or above the line.')
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
