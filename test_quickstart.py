import hashlib, io, json, os, pathlib, socket, tarfile, tempfile, unittest
from unittest.mock import patch, MagicMock
import quickstart as q

class Quickstart(unittest.TestCase):
    def gpu(self,i,cap="7.5",free=22500):
        return dict(index=str(i), uuid=f"GPU-{i:08x}-1234", name="RTX 2080 Ti",cap=cap,total=22528,free=free)
    def test_gpu_selection(self):
        self.assertEqual([g["index"] for g in q.choose_gpus([self.gpu(i) for i in range(5)])],["0","1","2","3"])
        self.assertEqual(q.choose_gpus([self.gpu(i) for i in range(5)],"4,3,2,1")[0]["index"],"4")
    def test_gpu_reject_wrong_cap_and_busy(self):
        for bad in [self.gpu(3,"8.9"),self.gpu(3,free=19000)]:
            with self.assertRaises(RuntimeError):q.choose_gpus([self.gpu(i) for i in range(3)]+[bad])
        with self.assertRaises(RuntimeError):q.choose_gpus([self.gpu(i) for i in range(4)],"0,0,1,2")
    def test_gpu_csv(self):
        self.assertEqual(q.parse_gpus("0, GPU-1234-5678, RTX 2080 Ti, 7.5, 22528, 22500")[0]["total"],22528)
    def test_owned_env(self):
        with patch.dict(os.environ,{"LLAMA_EXPERIMENT_UNUSED":"1"}):
            e=q.proc_env([self.gpu(i) for i in range(4)])
        self.assertNotIn("LLAMA_EXPERIMENT_UNUSED",e)
        self.assertEqual(e["CUDA_VISIBLE_DEVICES"],",".join(self.gpu(i)["uuid"] for i in range(4)))
    def test_hash_reject_and_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"m";p.write_bytes(b"hello")
            spec={"size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}
            receipt=p.with_suffix(".receipt")
            q.verify(p,spec,receipt);self.assertTrue(receipt.exists())
            with patch.object(q,"sha256",side_effect=AssertionError("should be cached")):q.verify(p,spec,receipt)
            p.write_bytes(b"world")
            with self.assertRaises(RuntimeError):q.verify(p,spec,receipt,force=True)
    def test_download_resume(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"model";part=p.with_name("model.part");part.write_bytes(b"abc")
            spec={"size":6,"sha256":hashlib.sha256(b"abcdef").hexdigest(),"url":"https://example.org/test"}
            class Response(io.BytesIO):
                status=206; headers={"Content-Range":"bytes 3-5/6"}
            with patch.object(q.urllib.request,"urlopen",return_value=Response(b"def")) as m:
                q.fetch(spec,p)
                self.assertEqual(m.call_args.args[0].get_header("Range"),"bytes=3-")
            self.assertEqual(p.read_bytes(),b"abcdef")
    def test_download_reject_bad_range(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"model";p.with_name("model.part").write_bytes(b"abc")
            s={"size":6,"sha256":"a"*64,"url":"https://example.org/test"}
            class Response(io.BytesIO):
                status=206;headers={"Content-Range":"bytes 2-5/6"}
            with patch.object(q.urllib.request,"urlopen",return_value=Response(b"x")):
                with self.assertRaises(RuntimeError):q.fetch(s,p)
            self.assertFalse(p.exists())
    def test_port_reject_used(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1",0))
            with self.assertRaises(RuntimeError):q.check_port(s.getsockname()[1])
    @unittest.skipUnless(hasattr(tarfile,"data_filter"),"security-patched tarfile needed")
    def test_archive_safe(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td); archive=root/"okay.tar.gz"
            with tarfile.open(archive,"w:gz") as t:
                info=tarfile.TarInfo("muse-glimmer-sm75/llama-server")
                info.size=1;info.mode=0o755;t.addfile(info,io.BytesIO(b"x"))
            q.extract_archive(archive,root/"runtime")
            self.assertEqual((root/"runtime"/"llama-server").read_bytes(),b"x")
    @unittest.skipUnless(hasattr(tarfile,"data_filter"),"security-patched tarfile needed")
    def test_archive_escape(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);archive=root/"bad.tar.gz"
            with tarfile.open(archive,"w:gz") as t:
                info=tarfile.TarInfo("../escape");info.size=1;t.addfile(info,io.BytesIO(b"x"))
            with self.assertRaises(tarfile.TarError):q.extract_archive(archive,root/"runtime")
            self.assertFalse((root/"escape").exists())
    def test_health_requires_models(self):
        class R(io.BytesIO):status=200
        with patch.object(q.urllib.request,"urlopen",return_value=R(b'{"status":"error"}')):
            self.assertFalse(q.open_health(8080))
        with patch.object(q.urllib.request,"urlopen",return_value=R(b'{"status":"ok"}')):
            self.assertTrue(q.open_health(8080))
        with patch.object(q.urllib.request,"urlopen",return_value=R(b'{"data":[{"id":"local"}]}')):
            self.assertTrue(q.open_health(8080,"/v1/models"))
        with patch.object(q.urllib.request,"urlopen",return_value=R(b'{"data":[]}')):
            self.assertFalse(q.open_health(8080,"/v1/models"))
    def test_no_download_without_license(self):
        with patch.object(q,"doctor",side_effect=AssertionError("doctor should not run")):
            extra=["--allow-source-preview"] if q.PROFILE["kind"]=="source-preview" else []
            self.assertEqual(q.main(["start","--download-model",*extra]),1)
    def test_source_gate(self):
        if q.PROFILE["kind"]=="source-preview":
            with patch.object(q,"doctor",side_effect=AssertionError("doctor should not run")):
                self.assertEqual(q.main(["start","--model","not-a-model.gguf"]),1)
    def test_plan_no_writes(self):
        with tempfile.TemporaryDirectory() as td:
            dest=pathlib.Path(td)/"unused"
            with patch.object(q,"doctor",side_effect=AssertionError("doctor should not run")):
                self.assertEqual(q.main(["plan","--state-dir",str(dest)]),0)
            self.assertFalse(dest.exists())
    def test_owned_shutdown_and_ready(self):
        with tempfile.TemporaryDirectory() as td:
            a=MagicMock();b=MagicMock()
            a.poll.return_value=None;b.poll.return_value=None
            exe=pathlib.Path(td)/"runtime"
            with patch.object(q.subprocess,"Popen",side_effect=[a,b]) as start, patch.object(q,"check_port"), patch.object(q,"wait_ready") as ready, patch.object(q,"terminal_chat") as chat, patch.object(q,"stop_owned") as stop:
                q.run_servers(pathlib.Path(td),exe,{},pathlib.Path(td)/"model",18061,18060,exe,True)
                self.assertEqual(start.call_count,2);self.assertEqual(ready.call_count,2)
                chat.assert_called_once_with(18061)
                self.assertEqual([c.args[0] for c in stop.call_args_list],[b,a])
    def test_failed_readiness_stops_only_started_worker(self):
        with tempfile.TemporaryDirectory() as td:
            a=MagicMock();a.poll.return_value=1
            exe=pathlib.Path(td)/"runtime"
            with patch.object(q.subprocess,"Popen",return_value=a) as start, patch.object(q,"check_port"), patch.object(q,"stop_owned") as stop:
                with self.assertRaises(RuntimeError):
                    q.run_servers(pathlib.Path(td),exe,{},pathlib.Path(td)/"model",18061,18060,exe,True)
                self.assertEqual(start.call_count,1);stop.assert_called_once_with(a)
if __name__=="__main__":unittest.main()
