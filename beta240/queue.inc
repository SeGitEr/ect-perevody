    def available(self,automatic,cutoff=None,now=None):
        """Cloud retention never silently discards a pending local upload."""
        now=time.time() if now is None else now
        dirty=False
        for x in self.items:
            if not Path(x['path']).is_file():
                if x.get('error_kind')!='missing':x.update(error_kind='missing',last_error='Локальный файл недоступен.');dirty=True
            elif x.get('error_kind')=='missing':
                x.pop('error_kind',None);x.pop('last_error',None);dirty=True
        if dirty:self.save()
        return next((x for x in self.items if not x.get('paused') and x.get('error_kind')!='missing' and (automatic or not x.get('automatic')) and x.get('retry',0)<=now),None)
    def pause(self,item,value=True):
        if item in self.items:
            item['paused']=bool(value)
            if not value:item['retry']=0
            self.save()
    def remove(self,item):
        if item in self.items:self.items.remove(item);self.save()
