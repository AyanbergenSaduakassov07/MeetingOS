import { Copy } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { toast } from '@/components/ui/use-toast';

/** MCP endpoint and a ready-to-paste client config. The API key is always a placeholder. */
export function IntegrationsSettings() {
  const { t } = useTranslation();
  const url = `${window.location.origin}/mcp`;
  const config = JSON.stringify(
    {
      mcpServers: {
        saidkeep: { url, headers: { Authorization: 'Bearer YOUR_API_KEY' } },
      },
    },
    null,
    2,
  );

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(config);
      toast({ title: t('integrations.copied') });
    } catch {
      toast({ title: t('integrations.copyFailed'), variant: 'destructive' });
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-6 py-6" data-testid="integrations-settings">
      <h2 className="font-display text-xl font-semibold">{t('integrations.title')}</h2>
      <p className="mt-2 max-w-2xl text-sm text-muted-foreground">{t('integrations.help')}</p>

      <h3 className="mt-6 text-sm font-semibold">{t('integrations.endpoint')}</h3>
      <code
        data-testid="mcp-url"
        className="mt-1.5 block break-all rounded-md border border-border bg-card px-3 py-2 text-sm"
      >
        {url}
      </code>

      <h3 className="mt-6 text-sm font-semibold">{t('integrations.config')}</h3>
      <pre
        // biome-ignore lint/a11y/noNoninteractiveTabindex: scrollable region must be keyboard reachable
        tabIndex={0}
        className="mt-1.5 overflow-x-auto rounded-md border border-border bg-card p-3 text-sm"
      >
        {config}
      </pre>
      <p className="mt-2 text-xs text-muted-foreground">{t('integrations.keyNote')}</p>
      <Button type="button" variant="outline" className="mt-3" onClick={() => void copy()}>
        <Copy aria-hidden="true" className="size-4" />
        {t('integrations.copy')}
      </Button>
    </div>
  );
}
