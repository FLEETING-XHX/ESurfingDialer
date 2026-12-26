#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQuickStyle>
#include <QQuickWindow>
#include <QFontDatabase>
#include <QStandardPaths>
#include <QTemporaryDir>
#include <QTimer>
#include <QWindow>
#include <memory>
#include <windows.h>
#include <dwmapi.h>
#include <shellapi.h>
#include "ClientBridge.h"
#include "LocalClientServices.h"
#include "Native2082Cipher.h"

namespace {
class BackgroundNotice {
public:
    explicit BackgroundNotice(HWND window) {
        icon_.cbSize = sizeof(icon_);
        icon_.hWnd = window;
        icon_.uID = 1;
    }
    ~BackgroundNotice() { hide(); }

    void show() {
        hide();
        icon_.uFlags = NIF_ICON | NIF_TIP;
        icon_.hIcon = LoadIconW(nullptr, MAKEINTRESOURCEW(32512));
        wcscpy_s(icon_.szTip, L"天翼校园");
        added_ = Shell_NotifyIconW(NIM_ADD, &icon_) != FALSE;
        if (!added_) return;
        icon_.uFlags = NIF_INFO;
        icon_.dwInfoFlags = NIIF_INFO;
        wcscpy_s(icon_.szInfoTitle, L"天翼校园");
        wcscpy_s(icon_.szInfo, L"客户端已最小化。可从任务栏恢复窗口。");
        Shell_NotifyIconW(NIM_MODIFY, &icon_);
    }

    void hide() {
        if (added_) Shell_NotifyIconW(NIM_DELETE, &icon_);
        added_ = false;
    }

private:
    NOTIFYICONDATAW icon_{};
    bool added_ = false;
};
}

int main(int argc,char** argv){
    QGuiApplication app(argc,argv);
    QCoreApplication::setOrganizationName("ESurfingDialer");
    QCoreApplication::setApplicationName("ESurfingDialerWindowsCpp");
    QQuickStyle::setStyle("Basic");
    const auto regularFont=QFontDatabase::addApplicationFont(":/fonts/NotoSansSC-Regular.ttf");
    const auto boldFont=QFontDatabase::addApplicationFont(":/fonts/NotoSansSC-Bold.ttf");
    app.setFont(QFont("Noto Sans SC"));
    const bool smokeTest=app.arguments().contains("--smoke-test");
    if(smokeTest && (regularFont < 0 || boldFont < 0))return 5;
    const bool preview=app.arguments().contains("--preview");
    std::unique_ptr<QTemporaryDir> smokeDirectory;
    std::unique_ptr<esurfing::IClientServices> service;
    esurfing::LocalClientServices* local = nullptr;
    if(preview) {
        service=std::make_unique<esurfing::PreviewServices>();
    } else {
        auto directory=QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation);
        if(smokeTest){
            smokeDirectory=std::make_unique<QTemporaryDir>();
            if(!smokeDirectory->isValid())return 3;
            directory=smokeDirectory->path();
        }
        auto desktopService=std::make_unique<esurfing::LocalClientServices>(
            directory,
            esurfing::auth2104::productionAuth(esurfing::auth2104::native2082CipherFactory(),
                                              esurfing::auth2104::Channel::android2082), !smokeTest);
        local = desktopService.get();
        service = std::move(desktopService);
        if(smokeTest && service->snapshot().phase != esurfing::ConnectionPhase::offline)return 4;
    }
    esurfing::ClientBridge bridge(*service);
    QQmlApplicationEngine engine;
    auto warnings=std::make_shared<int>(0);
    QObject::connect(&engine,&QQmlApplicationEngine::warnings,&app,[warnings](const QList<QQmlError>& errors){*warnings+=static_cast<int>(errors.size());});
    QObject::connect(&engine,&QQmlApplicationEngine::objectCreationFailed,&app,[]{QCoreApplication::exit(1);},Qt::QueuedConnection);
    BOOL animateControls = TRUE;
    SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, &animateControls, 0);
    const auto startup = service->snapshot();
    const bool startMinimized = !preview && !smokeTest && startup.settings.autoStart &&
        startup.settings.startMinimized && app.arguments().contains("--windows-startup");
    engine.setInitialProperties({{"client",QVariant::fromValue(&bridge)},
                                 {"previewMode",preview},
                                 {"startMinimized",startMinimized},
                                 {"animateControls",animateControls != FALSE}});
    engine.loadFromModule("ESurfing","Main");
    if(engine.rootObjects().isEmpty())return 1;
    std::unique_ptr<BackgroundNotice> backgroundNotice;
    QObject noticeContext;
    if(auto* window=qobject_cast<QQuickWindow*>(engine.rootObjects().first())) {
        const DWORD rounded=2;
        const auto handle = reinterpret_cast<HWND>(window->winId());
        DwmSetWindowAttribute(handle,33,&rounded,sizeof(rounded));
        if (local && !smokeTest) {
            backgroundNotice = std::make_unique<BackgroundNotice>(handle);
            const auto updateNotice = [local, notice = backgroundNotice.get()](QWindow::Visibility visibility) {
                if (visibility == QWindow::Minimized && local->snapshot().settings.backgroundNotice)
                    notice->show();
                else
                    notice->hide();
            };
            QObject::connect(window, &QWindow::visibilityChanged, &noticeContext, updateNotice);
            updateNotice(window->visibility());
        }
    }
    QTimer connectionSettings;
    if (local && !smokeTest) {
        QObject::connect(&connectionSettings, &QTimer::timeout, &app,
                         [local] { local->applyConnectionSettings(); });
        connectionSettings.start(1000);
        if (startup.settings.autoConnect) {
            QTimer::singleShot(0, &bridge, [local, &bridge] {
                if (local->snapshot().phase == esurfing::ConnectionPhase::offline)
                    bridge.toggleConnection();
            });
        }
    }
    if(smokeTest){
        auto count=std::make_shared<int>(0);
        QObject::connect(&bridge,&esurfing::ClientBridge::stateChanged,&app,[count]{++*count;});
        QTimer::singleShot(1250,&app,[count,warnings]{QCoreApplication::exit(*count==0 && *warnings==0 ? 0 : 2);});
    }
    return app.exec();
}
