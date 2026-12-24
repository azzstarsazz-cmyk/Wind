import argostranslate.package as p
if not any(x.from_code=='en' and x.to_code=='ru' for x in p.get_installed_packages()):
 p.update_package_index(); model=next(x for x in p.get_available_packages() if x.from_code=='en' and x.to_code=='ru');p.install_from_path(model.download())
