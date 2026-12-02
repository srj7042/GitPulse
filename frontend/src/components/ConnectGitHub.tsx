import React, { useState } from "react";
import { Activity, ChevronDown, ChevronUp, Github, KeyRound, RefreshCw, ShieldCheck, Sparkles } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { Button, Card } from "./ui/Primitives";

export function ConnectGitHub() {
  const { githubConfigured, refreshAuth } = useAuth();
  const [connecting, setConnecting] = useState(false);
  const [showManual, setShowManual] = useState(false);
  const [error, setError] = useState<string | null>(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get("error");
  });

  const [appId, setAppId] = useState("");
  const [appSlug, setAppSlug] = useState("");
  const [clientId, setClientId] = useState("");
  const [clientSecret, setClientSecret] = useState("");
  const [privateKey, setPrivateKey] = useState("");
  const [webhookSecret, setWebhookSecret] = useState("");

  const handleOneClickManifest = async () => {
    setConnecting(true);
    setError(null);
    try {
      const { action_url, manifest } = await api.getGitHubManifest();
      const form = document.createElement("form");
      form.method = "POST";
      form.action = action_url;
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = "manifest";
      input.value = manifest;
      form.appendChild(input);
      document.body.appendChild(form);
      form.submit();
    } catch (err: any) {
      setError(err?.message || "Unable to start GitHub App setup.");
      setConnecting(false);
    }
  };

  const handleManualConfigure = async (e: React.FormEvent) => {
    e.preventDefault();
    setConnecting(true);
    setError(null);
    try {
      await api.configureGitHubApp({
        app_id: appId,
        app_slug: appSlug,
        client_id: clientId,
        client_secret: clientSecret,
        private_key: privateKey,
        webhook_secret: webhookSecret,
      });
      await refreshAuth();
    } catch (err: any) {
      setError(err?.message || "Failed to save GitHub App credentials.");
    } finally {
      setConnecting(false);
    }
  };

  const handleConnect = async () => {
    setConnecting(true);
    setError(null);
    try {
      const { url } = await api.getGitHubLoginUrl();
      window.location.href = url;
    } catch (err: any) {
      setError(err?.message || "Unable to start GitHub connection.");
      setConnecting(false);
    }
  };

  const handleInstall = async () => {
    setConnecting(true);
    setError(null);
    try {
      const { url } = await api.getGitHubInstallUrl();
      window.location.href = url;
    } catch (err: any) {
      setError(err?.message || "Unable to open GitHub App installation.");
      setConnecting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#09090B] px-4 py-8">
      <div className="w-full max-w-md space-y-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-[#27272A] bg-[#141417]">
            <Activity className="h-5 w-5 text-[#8B5CF6]" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-[#FAFAFA]">GitPulse</h1>
            <p className="text-xs text-[#A1A1AA]">Personal GitHub Command Center</p>
          </div>
        </div>

        <Card className="p-6 space-y-5">
          <div className="space-y-1.5">
            <h2 className="text-base font-medium text-[#FAFAFA]">Connect your GitHub account</h2>
            <p className="text-xs leading-relaxed text-[#A1A1AA]">
              Authorize the GitPulse GitHub App to automatically discover your accessible
              repositories and synchronize commits, pull requests, issues, releases, and Actions.
            </p>
          </div>

          {error && (
            <div className="rounded-md border border-[#EF4444]/30 bg-[#EF4444]/10 p-3 text-xs text-[#EF4444]">
              {error}
            </div>
          )}

          {!githubConfigured ? (
            <div className="space-y-3">
              <Button
                variant="primary"
                className="w-full"
                onClick={handleOneClickManifest}
                disabled={connecting}
              >
                <Sparkles className="h-4 w-4" />
                {connecting ? "Redirecting to GitHub..." : "Setup & Connect GitHub (1-Click)"}
              </Button>
              <p className="text-[11px] text-[#A1A1AA] text-center">
                Automatically creates your private GitPulse GitHub App with minimum required
                permissions and connects your account.
              </p>

              <div className="border-t border-[#27272A] pt-3">
                <button
                  type="button"
                  onClick={() => setShowManual((s) => !s)}
                  className="flex w-full items-center justify-between text-xs text-[#A1A1AA] hover:text-[#FAFAFA]"
                >
                  <span className="flex items-center gap-1.5">
                    <KeyRound className="h-3.5 w-3.5" />
                    Already have a GitHub App? Enter credentials
                  </span>
                  {showManual ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                </button>

                {showManual && (
                  <form onSubmit={handleManualConfigure} className="mt-3 space-y-2.5">
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        type="text"
                        required
                        value={appId}
                        onChange={(e) => setAppId(e.target.value)}
                        placeholder="App ID"
                        className="h-8 rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
                      />
                      <input
                        type="text"
                        value={appSlug}
                        onChange={(e) => setAppSlug(e.target.value)}
                        placeholder="App Slug (optional)"
                        className="h-8 rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
                      />
                    </div>
                    <input
                      type="text"
                      required
                      value={clientId}
                      onChange={(e) => setClientId(e.target.value)}
                      placeholder="Client ID"
                      className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
                    />
                    <input
                      type="password"
                      required
                      value={clientSecret}
                      onChange={(e) => setClientSecret(e.target.value)}
                      placeholder="Client Secret"
                      className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
                    />
                    <textarea
                      required
                      rows={3}
                      value={privateKey}
                      onChange={(e) => setPrivateKey(e.target.value)}
                      placeholder="-----BEGIN RSA PRIVATE KEY-----"
                      className="w-full rounded-md border border-[#27272A] bg-[#09090B] p-2.5 font-mono text-[11px] text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
                    />
                    <input
                      type="password"
                      value={webhookSecret}
                      onChange={(e) => setWebhookSecret(e.target.value)}
                      placeholder="Webhook Secret (optional)"
                      className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
                    />
                    <Button type="submit" variant="secondary" className="w-full" disabled={connecting}>
                      {connecting ? "Saving..." : "Save & Enable GitHub Connect"}
                    </Button>
                  </form>
                )}
              </div>
            </div>
          ) : (
            <div className="space-y-2.5">
              <Button
                variant="primary"
                className="w-full"
                onClick={handleConnect}
                disabled={connecting}
              >
                <Github className="h-4 w-4" />
                {connecting ? "Redirecting to GitHub..." : "Connect GitHub"}
              </Button>

              <Button
                variant="secondary"
                className="w-full"
                onClick={handleInstall}
                disabled={connecting}
              >
                <RefreshCw className="h-4 w-4" />
                Install GitHub App on Repositories
              </Button>
            </div>
          )}

          <div className="border-t border-[#27272A] pt-4 space-y-2 text-xs text-[#A1A1AA]">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-3.5 w-3.5 text-[#22C55E]" />
              <span>Server-side encrypted tokens &amp; HttpOnly session cookies</span>
            </div>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-3.5 w-3.5 text-[#22C55E]" />
              <span>Minimum-privilege GitHub App permissions &amp; verified webhooks</span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
