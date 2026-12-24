package dev.apsoft.admin

import android.annotation.SuppressLint
import android.app.DownloadManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.view.View
import android.webkit.CookieManager
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout

class MainActivity : AppCompatActivity() {

    private lateinit var web: WebView
    private lateinit var atualizar: SwipeRefreshLayout
    private lateinit var progresso: ProgressBar
    private lateinit var offline: LinearLayout

    private var carregando = true
    private var callbackArquivos: ValueCallback<Array<Uri>>? = null

    private val escolherArquivos =
        registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { resultado ->
            val uris = WebChromeClient.FileChooserParams.parseResult(resultado.resultCode, resultado.data)
                ?: resultado.data?.clipData?.let { clip -> Array(clip.itemCount) { clip.getItemAt(it).uri } }
            callbackArquivos?.onReceiveValue(uris)
            callbackArquivos = null
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)
        splash.setKeepOnScreenCondition { carregando && savedInstanceState == null }
        setContentView(R.layout.activity_main)

        web = findViewById(R.id.web)
        atualizar = findViewById(R.id.atualizar)
        progresso = findViewById(R.id.progresso)
        offline = findViewById(R.id.offline)

        configurarWebView()

        atualizar.setColorSchemeResources(R.color.roxo, R.color.ciano)
        atualizar.setProgressBackgroundColorSchemeResource(R.color.card)
        atualizar.setOnChildScrollUpCallback { _, _ -> web.scrollY > 0 }
        atualizar.setOnRefreshListener { web.reload() }

        findViewById<Button>(R.id.tentar).setOnClickListener {
            offline.visibility = View.GONE
            web.reload()
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (web.canGoBack()) web.goBack() else finish()
            }
        })

        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState)
        } else {
            web.loadUrl(urlInicial(intent))
        }
        // não segura a splash para sempre se a rede estiver lenta
        web.postDelayed({ carregando = false }, 4000)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        intent.data?.let { web.loadUrl(urlInicial(intent)) }
    }

    private fun urlInicial(intent: Intent?): String {
        val dado = intent?.data
        return if (dado != null && dado.host == BuildConfig.PAINEL_HOST) dado.toString() else BuildConfig.PAINEL_URL
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun configurarWebView() {
        CookieManager.getInstance().apply {
            setAcceptCookie(true)
            setAcceptThirdPartyCookies(web, false)
        }
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            loadWithOverviewMode = true
            useWideViewPort = true
            builtInZoomControls = true
            displayZoomControls = false
            allowFileAccess = false
            allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            mediaPlaybackRequiresUserGesture = true
            setSupportMultipleWindows(false)
            userAgentString = "$userAgentString ApSoftAdmin/${BuildConfig.VERSION_NAME}"
        }

        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val uri = request.url
                val doPainel = (uri.scheme == "https" && uri.host == BuildConfig.PAINEL_HOST)
                if (doPainel) return false
                abrirFora(uri)
                return true
            }

            override fun onPageStarted(view: WebView, url: String?, favicon: android.graphics.Bitmap?) {
                progresso.visibility = View.VISIBLE
            }

            override fun onPageFinished(view: WebView, url: String?) {
                carregando = false
                atualizar.isRefreshing = false
                progresso.visibility = View.GONE
                CookieManager.getInstance().flush()
            }

            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) {
                    carregando = false
                    atualizar.isRefreshing = false
                    offline.visibility = View.VISIBLE
                }
            }
        }

        web.webChromeClient = object : WebChromeClient() {
            override fun onProgressChanged(view: WebView, newProgress: Int) {
                progresso.progress = newProgress
                if (newProgress >= 100) progresso.visibility = View.GONE
            }

            override fun onShowFileChooser(
                webView: WebView,
                filePathCallback: ValueCallback<Array<Uri>>,
                fileChooserParams: FileChooserParams,
            ): Boolean {
                callbackArquivos?.onReceiveValue(null)
                callbackArquivos = filePathCallback
                return try {
                    val intent = fileChooserParams.createIntent().apply {
                        if (fileChooserParams.mode == FileChooserParams.MODE_OPEN_MULTIPLE) {
                            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
                        }
                    }
                    escolherArquivos.launch(intent)
                    true
                } catch (e: ActivityNotFoundException) {
                    callbackArquivos = null
                    false
                }
            }
        }

        // PDFs de orçamentos e contratos, currículos etc.: baixa com a sessão do painel
        web.setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
            val nome = URLUtil.guessFileName(url, contentDisposition, mimeType)
            val pedido = DownloadManager.Request(Uri.parse(url)).apply {
                setMimeType(mimeType)
                addRequestHeader("Cookie", CookieManager.getInstance().getCookie(url) ?: "")
                addRequestHeader("User-Agent", userAgent)
                setTitle(nome)
                setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, nome)
            }
            (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(pedido)
            Toast.makeText(this, getString(R.string.baixando, nome), Toast.LENGTH_SHORT).show()
        }
    }

    /** WhatsApp, e-mail, telefone, site público e qualquer outro endereço abrem no app certo. */
    private fun abrirFora(uri: Uri) {
        val intent = if (uri.scheme == "intent") {
            try {
                Intent.parseUri(uri.toString(), Intent.URI_INTENT_SCHEME).apply {
                    addCategory(Intent.CATEGORY_BROWSABLE)
                    component = null
                    selector = null
                }
            } catch (e: Exception) {
                return
            }
        } else {
            Intent(Intent.ACTION_VIEW, uri)
        }
        try {
            startActivity(intent)
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(this, R.string.sem_app, Toast.LENGTH_SHORT).show()
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        web.saveState(outState)
    }

    override fun onPause() {
        super.onPause()
        CookieManager.getInstance().flush()
    }
}
