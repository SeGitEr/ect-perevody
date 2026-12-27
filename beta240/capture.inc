    def _capture_video(self):
        writer=None;frames=0;number=0;partial=self.temp_dir/'screen.partial.avi'
        def seal():
            nonlocal writer,number,frames
            if writer is not None:
                writer.release();writer=None
                if frames:
                    secure_publish(partial,self.temp_dir/f'screen-{number:06d}.avi')
                    number+=1;frames=0
                elif partial.exists():partial.unlink()
        try:
            x,y,w,h=self.region;mw,mh,fps,*_=self.profile
            ratio=min(1,mw/w,mh/h);ow=max(2,int(w*ratio)//2*2);oh=max(2,int(h*ratio)//2*2)
            with old.mss.MSS() as sct:
                area=dict(left=x,top=y,width=w,height=h)
                while not self.stop_event.is_set():
                    t=time.perf_counter()
                    if not self.pause_event.is_set():
                        if writer is None:
                            writer=old.cv2.VideoWriter(str(partial),old.cv2.VideoWriter_fourcc(*'XVID'),fps,(ow,oh))
                            if not writer.isOpened():raise RuntimeError('Не удалось открыть промежуточный видеофайл.')
                        frame=old.cv2.cvtColor(old.np.array(sct.grab(area)),old.cv2.COLOR_BGRA2BGR)
                        if (ow,oh)!=(w,h):frame=old.cv2.resize(frame,(ow,oh),interpolation=old.cv2.INTER_AREA)
                        writer.write(frame);frames+=1
                        if frames>=fps*SEGMENT_SECONDS:seal()
                    self.stop_event.wait(max(.001,1/fps-(time.perf_counter()-t)))
            seal()
        except Exception as e:self.video_error=str(e)
        finally:
            if writer is not None:
                try:seal()
                except Exception as e:self.video_error=str(e)
