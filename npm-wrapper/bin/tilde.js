#!/usr/bin/env node

/**
 * tilde-ai: A thin wrapper to run the tilde MCP server.
 * It tries to find 'tilde' in the PATH, or falls back to 'uvx tilde-ai'.
 */

const { spawn } = require('child_process');

function checkCommand(command, args = ['--help']) {
    return new Promise((resolve) => {
        const check = spawn(command, args, {
            stdio: ['ignore', 'pipe', 'pipe'],
            shell: false
        });

        // Set a timeout to prevent hanging
        const timeout = setTimeout(() => {
            check.kill();
            resolve(false);
        }, 3000);

        check.on('close', (code) => {
            clearTimeout(timeout);
            resolve(code === 0);
        });
        check.on('error', () => {
            clearTimeout(timeout);
            resolve(false);
        });
    });
}

async function run() {
    const args = process.argv.slice(2);

    // Default to 'serve' if no args provided (useful for MCP configs)
    if (args.length === 0) {
        args.push('serve');
    }

    // 1. Try 'tilde' directly
    const hasTilde = await checkCommand('tilde');
    if (hasTilde) {
        spawn('tilde', args, { stdio: 'inherit' });
        return;
    }

    // 2. Try 'uvx tilde-ai'
    const hasUv = await checkCommand('uv', ['--version']);
    if (hasUv) {
        console.error('Info: tilde not found in PATH, falling back to uvx --from tilde-ai tilde...');
        spawn('uvx', ['--from', 'tilde-ai', 'tilde', ...args], { stdio: 'inherit' });
        return;
    }

    // 3. Failure
    console.error('\nError: tilde-ai requires either "tilde" (installed via pip) or "uv" to be available in your PATH.');
    console.error('\nTo fix this, please install tilde via pip:');
    console.error('  pip install tilde-ai');
    console.error('\nOr install uv (recommended):');
    console.error('  https://docs.astral.sh/uv/getting-started/installation/');
    process.exit(1);
}

run().catch(err => {
    console.error(err);
    process.exit(1);
});
