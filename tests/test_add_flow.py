import os,subprocess,sys,tempfile,unittest
from pathlib import Path

class AddFlowUI(unittest.TestCase):
    def test_manager_multiple_links_and_explicit_validation(self):self.run_product('manager')
    def test_lite_multiple_links_without_library_and_explicit_validation(self):self.run_product('lite')
    def run_product(self,product):
        with tempfile.TemporaryDirectory() as folder:
            env=dict(os.environ,WVD_DATA_DIR=str(Path(folder)/'data'),WVD_PRODUCT=product,QT_QPA_PLATFORM='offscreen',PYTHONUTF8='1')
            result=subprocess.run([sys.executable,'-X','utf8',__file__,'--check',product],env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45)
            diagnostics=Path(folder)/'data/diagnostics/runtime.log'
            evidence=diagnostics.read_text(encoding='utf-8',errors='replace')[-12000:] if result.returncode and diagnostics.exists() else ''
            self.assertEqual(result.returncode,0,result.stdout+result.stderr+evidence)

def check(product):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import time,traceback
    from argparse import Namespace
    from unittest.mock import patch
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    import main
    root=Path(os.environ['WVD_DATA_DIR']).parent;errors=[];done=[];original=QApplication.exec
    def inspect(url,*args):
        key='one' if '/one' in url else 'two'
        return {'site':'B站','url':url,'title':key,'duration':1,'formats':[{'id':'best','label':'1080P','height':1080,'width':1920}],
                '_collection':{'site':'B站','url':url,'key':key,'title':key,'season':'源站分季标题','kind':'video','entries':[{'key':key,'title':key,'url':url}]}}
    def perform(info,format_id,output,*args,**kwargs):
        path=Path(output)/(info['title']+'.mp4');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'isolated workflow fixture');return {'path':str(path),'verified':True}
    def execute():
        app=QApplication.instance();window=next(w for w in app.topLevelWidgets() if type(w).__name__=='Window');ws=window.workspace
        def drive():
            try:
                if product=='manager':ws.store.library(root/'media','Test')
                else:window.output_path.setText(str(root/'media'))
                window.update_scheduler.refresh()
                assert window.update_button.isVisible()
                ws.open_add();app.processEvents();assert window.url_input.isVisible() and not ws.add_controls.isVisible()
                ws.add_flow.start_urls(['https://www.bilibili.com/video/one','https://www.bilibili.com/video/two'])
                deadline=time.monotonic()+12
                while time.monotonic()<deadline and (ws.add_flow.active_source is not None or any(row['status']=='pending' for row in ws.add_flow.sources)):
                    app.processEvents();time.sleep(.01)
                assert all(row['status']=='ready' for row in ws.add_flow.sources),ws.add_flow.sources
                assert ws.add_controls.isVisible() and not window.url_input.isVisible()
                assert not ws.add_flow.video_card.isVisible()
                assert window.download_button.isVisible() and ws.add_flow.back.isVisible()
                from PySide6.QtWidgets import QScrollArea
                parent=ws.add_controls.parentWidget()
                while parent and parent is not ws.add_dialog:
                    assert not isinstance(parent,QScrollArea),'outer form must not scroll'
                    parent=parent.parentWidget()
                if product=='manager':
                    assert ws.add_controls.season.text()==ws.add_controls.name.text()
                    assert '合集名' in ws.add_controls.season.placeholderText()
                    assert window.download_button.mapTo(ws.add_dialog,window.download_button.rect().bottomRight()).y()<ws.add_dialog.height(), 'download footer clipped'

                flow=ws.add_flow
                flow.select_source(0);flow.submission_source=0;ws.batch_preparing=True
                flow.submitted(21);flow.select_source(1)
                assert flow.current_source==0, 'preparing callback must retain its source'
                ws.batch_preparing=False;flow.submitted(0)
                assert flow.sources[0]['status']=='submitted' and flow.sources[1]['status']=='ready'
                flow.sources[0]['status']='ready';flow.total_added=0;flow.submission_source=None

                from PySide6.QtCore import QRect
                screen=type('SmallScreen',(),{'availableGeometry':lambda _:QRect(0,0,960,540)})()
                flow.rendering=True
                with patch.object(type(ws.add_dialog),'screen',return_value=screen):flow.show_results()
                flow.rendering=False;app.processEvents()
                button=window.download_button
                point=button.mapToGlobal(button.rect().bottomRight())
                assert screen.availableGeometry().contains(point),(point,ws.add_dialog.frameGeometry())
                if product=='manager':
                    ws.add_controls.advanced_button.click();app.processEvents()
                    assert flow.advanced_dialog.isVisible() and ws.add_controls.merge.height()>=20
                    flow.advanced_dialog.accept()

                import copy
                original_info=copy.deepcopy(window.info)
                image_info=copy.deepcopy(original_info);image_info['_kind']='images';image_info['_collection']['kind']='images'
                image_info['formats']=[{'id':'images','label':'保存原图'},{'id':'slideshow','label':'合成配乐视频'}]
                ws.inspected(image_info);window.info=image_info;window.quality.clear()
                for choice in image_info['formats']:window.quality.addItem(choice['label'],choice['id'])
                assert window.quality.isVisible() and window.quality.count()==2, 'image save modes must remain available'
                window.quality.setCurrentIndex(1);assert window.quality.currentData()=='slideshow'
                flow=ws.add_flow
                flow.sources[flow.current_source]['info']=image_info
                captured=[]
                with patch.object(ws.add_controls,'submit',side_effect=lambda:captured.append(window.quality.currentData())):
                    flow.submit_requested()
                assert captured and captured[0]=='slideshow',captured
                ws.last_enqueue_errors=['第一集：存储库只读'];flow.submitting=[]
                flow.submitted(0)
                assert '存储库只读' in flow.message.text(),flow.message.text()
                ws.last_enqueue_errors=[]
                flow.sources[flow.current_source]['info']=original_info
                ws.inspected(original_info);window.info=original_info
                if product=='lite':
                    assert window.output_path.isVisible() and window.path_button.isVisible(), 'plain save directory disappeared with old card'
                with patch.object(ws.add_controls,'submit',side_effect=ValueError('受控入队失败')):
                    ws.add_flow.submit_requested()
                assert ws.add_flow.message.isVisible() and '受控入队失败' in ws.add_flow.message.text(), 'enqueue failure must remain visible'
                for row in ws.add_flow.sources:row['error']=''
                ws.add_flow.select_source(0)
                window.download();deadline=time.monotonic()+12
                while time.monotonic()<deadline and (window.queue.active or window.queue.waiting):app.processEvents();time.sleep(.01)
                assert len(window.queue.completed_rows)==2,window.queue.rows()
                assert not ws.add_dialog.isVisible()
                ws.add_flow.start_urls(['https://www.douyin.com/video/1234567890123456789'],automatic=True)
                deadline=time.monotonic()+3
                while time.monotonic()<deadline and ws.add_flow.active_source is not None:app.processEvents();time.sleep(.01)
                assert ws.add_flow.sources[0]['status']=='validation' and window.browser_dialog is None
                assert ws.add_flow.validate.isVisible()
                ws.add_flow.select_source(0)
                assert ws.add_flow.message.isVisible() and ws.add_flow.message.text(), 'validation explanation must be visible'
                ws.add_dialog.hide();done.append(True)
            except BaseException:errors.append(traceback.format_exc())
            window.request_exit()
        QTimer.singleShot(100,drive);QTimer.singleShot(35000,window.request_exit);return original()
    with patch.object(QApplication,'exec',side_effect=execute),patch('collection_media.inspect_collection',side_effect=inspect),patch('engine._perform_download',side_effect=perform):main.gui(Namespace(smoke_ui=False,url=None,screenshot=None))
    assert not errors,errors
    assert done

if __name__=='__main__':
    if '--check' in sys.argv:
        try:check(sys.argv[-1])
        except BaseException:
            import traceback
            traceback.print_exc(file=sys.__stderr__);raise SystemExit(1)
    else:unittest.main()
