from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import os
import re

class Encuentra24Scraper:
    def __init__(self):
        self.base_url = 'https://www.encuentra24.com'
        self.properties = []
        self.seen_urls = set()
        print('Configurando Chrome...')

        options = webdriver.ChromeOptions()
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--lang=es')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', "
            "{get: function(){return false}})"
        )
        self.driver.set_page_load_timeout(30)

        print('Chrome abierto. No cierres la ventana.\n')
        self._select_panama()

    def _select_panama(self):
        print('Seleccionando Panama...')
        self.driver.get('https://www.encuentra24.com')
        time.sleep(4)
        try:
            links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="panama-e"]')
            if links:
                links[0].click()
                time.sleep(3)
        except:
            pass
        self._dismiss_popups()
        print('Listo.\n')

    def _dismiss_popups(self):
        try:
            for txt in ['Aceptar', 'Accept', 'OK', 'Stay in Panama', 'Block', 'No thanks']:
                btns = self.driver.find_elements(
                    By.XPATH, "//*[contains(text(),'" + txt + "')]"
                )
                for btn in btns:
                    try:
                        if btn.is_displayed():
                            btn.click()
                            time.sleep(0.5)
                    except:
                        pass
        except:
            pass

    def _scroll_down(self):
        for i in range(3):
            self.driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight);"
            )
            time.sleep(1.5)

    def _click_next_page(self):
        """Click the Next page button using JavaScript click"""
        try:
            next_btn = self.driver.find_elements(
                By.CSS_SELECTOR, '.d3-pagination__arrow--next'
            )
            if next_btn:
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", next_btn[0]
                )
                time.sleep(1)
                self.driver.execute_script("arguments[0].click();", next_btn[0])
                time.sleep(4)
                return True

            spans = self.driver.find_elements(
                By.XPATH, "//span[contains(text(),'Next page')]"
            )
            if spans:
                self.driver.execute_script("arguments[0].click();", spans[0])
                time.sleep(4)
                return True

            return False
        except Exception as e:
            print('  Error paginacion: ' + str(e)[:80])
            return False

    def _get_property_links(self):
        """Extract property links from current page"""
        self._scroll_down()
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            if not any(p in href for p in [
                'for-sale-apartment', 'for-sale-house', 'for-sale-commercial',
                'for-sale-lot', 'for-sale-office', 'for-sale-farm',
                'for-sale-building', 'for-sale-beachfront',
                'venta-de-apartamento', 'venta-de-casa',
            ]):
                continue
            if href.count('/') < 3:
                continue
            full = href if href.startswith('http') else self.base_url + href
            if '?page=' in full or 'contactmodal' in full:
                continue
            lower = full.lower()
            if any(skip in lower for skip in ['/publish', '/login', '/register']):
                continue
            if full in self.seen_urls:
                continue
            if full not in links:
                links.append(full)
        return links

    def scrape_property(self, url):
        try:
            self.driver.get(url)
            time.sleep(2)
            self.seen_urls.add(url)
            self._dismiss_popups()
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            bad_titles = [
                'Statistics', 'Publish Ads', 'Apartments', 'Houses',
                'Commercial', 'Land', 'Offices', 'Farms', 'Buildings',
                'Map', 'Make an appointment',
            ]
            titulo = ''
            h1 = soup.select_one('h1')
            if h1:
                t = h1.get_text(strip=True)
                if t not in bad_titles and len(t) > 3:
                    titulo = t
            if not titulo:
                parts = url.split('/')
                if len(parts) > 4:
                    titulo = parts[-1].replace('-', ' ').title()

            data = {
                'url': url,
                'titulo': titulo,
                'precio': self._extract_price(soup),
                'ubicacion': self._extract_location(soup),
                'descripcion': self._get_long_text(soup),
                'fecha_scraping': pd.Timestamp.now().isoformat(),
            }

            # Extract m2
            page_text = soup.get_text()
            m2_match = re.search(r'(\d[\d,]*)\s*m[2\u00b2]', page_text)
            if m2_match:
                n = m2_match.group(1).replace(',', '')
                try:
                    val = int(n)
                    if 10 < val < 50000:
                        data['metros_cuadrados'] = val
                except:
                    pass

            # Extract specs from short elements
            for s in soup.find_all(['span', 'div', 'li']):
                t = s.get_text(strip=True)
                if len(t) > 80:
                    continue
                tl = t.lower()

                if (any(w in tl for w in ['habitac', 'dormitorio', 'bedroom', 'recamara'])
                        and 'habitaciones' not in data):
                    match = re.search(r'(\d+)', t)
                    if match:
                        val = int(match.group(1))
                        if 0 < val < 20:
                            data['habitaciones'] = val

                elif (any(w in tl for w in ['bano', 'bathroom'])
                      and 'banos' not in data):
                    match = re.search(r'(\d+)', t)
                    if match:
                        val = int(match.group(1))
                        if 0 < val < 15:
                            data['banos'] = val

                elif (any(w in tl for w in ['estac', 'parqueo', 'parking'])
                      and 'estacionamientos' not in data):
                    match = re.search(r'(\d+)', t)
                    if match:
                        val = int(match.group(1))
                        if 0 < val < 20:
                            data['estacionamientos'] = val

            if titulo or data.get('precio'):
                return data
            return None
        except Exception as e:
            print('  Error propiedad: ' + str(e)[:80])
            return None

    def run(self, max_pages=10):
        cats = [
            '/panama-en/real-estate-for-sale-apartments-condos',
            '/panama-en/real-estate-for-sale-houses-homes',
            '/panama-en/real-estate-for-sale-lots-land',
            '/panama-en/real-estate-for-sale-offices',
        ]
        for cat in cats:
            cat_name = cat.split('/')[-1]
            print('\n=== ' + cat_name + ' ===')

            # Navigate to category page
            try:
                self.driver.get(self.base_url + cat)
            except:
                print('  Error cargando categoria. Saltando.')
                continue
            time.sleep(5)
            self._dismiss_popups()

            empty_pages = 0
            for page in range(1, max_pages + 1):
                print('\nPagina ' + str(page) + ':')
                links = self._get_property_links()
                print('  ' + str(len(links)) + ' NUEVAS propiedades')

                if not links:
                    empty_pages += 1
                    if empty_pages >= 2:
                        print('  2 paginas sin nuevas. Siguiente categoria.')
                        break
                else:
                    empty_pages = 0

                for i, link in enumerate(links):
                    prop = self.scrape_property(link)
                    if prop:
                        self.properties.append(prop)
                        t = prop.get('titulo', '')[:40]
                        p = prop.get('precio', 'N/A')
                        m = prop.get('metros_cuadrados', '?')
                        print('  [' + str(i+1) + '/' + str(len(links))
                              + '] ' + t + ' | $' + str(p)
                              + ' | ' + str(m) + 'm2')
                    else:
                        print('  [' + str(i+1) + '/' + str(len(links))
                              + '] skip')
                    time.sleep(random.uniform(1.5, 3))

                self.save()
                print('  Total unicas: ' + str(len(self.properties)))

                # Navigate back to category and go to next page
                try:
                    self.driver.get(self.base_url + cat)
                except:
                    print('  Error volviendo a listado.')
                    break
                time.sleep(4)
                self._dismiss_popups()

                # Click Next page button N times to reach page N+1
                reached = True
                for click_num in range(page):
                    success = self._click_next_page()
                    if not success:
                        print('  No se pudo llegar a pagina '
                              + str(page + 1))
                        reached = False
                        break
                if not reached:
                    break

        self.driver.quit()
        print('\n=== COMPLETADO: ' + str(len(self.properties))
              + ' propiedades unicas ===')

    def save(self):
        if self.properties:
            df = pd.DataFrame(self.properties)
            os.makedirs('data/raw', exist_ok=True)
            df.to_csv('data/raw/encuentra24.csv', index=False)
            print('  Guardadas ' + str(len(df))
                  + ' en data/raw/encuentra24.csv')

    def _get_long_text(self, soup):
        for div in soup.find_all('div'):
            text = div.get_text(strip=True)
            if len(text) > 200:
                return text[:1000]
        return ''

    def _extract_price(self, soup):
        for el in soup.find_all(['span', 'div', 'p', 'h2']):
            t = el.get_text(strip=True)
            if ('$' in t or 'USD' in t) and len(t) < 30:
                match = re.search(r'[\$]?\s*([\d,]+)', t)
                if match:
                    num_str = match.group(1).replace(',', '')
                    try:
                        p = float(num_str)
                        if 5000 < p < 50000000:
                            return p
                    except:
                        pass
        return None

    def _extract_location(self, soup):
        areas = [
            'Costa del Este', 'Punta Pacifica', 'San Francisco',
            'Bella Vista', 'El Cangrejo', 'Obarrio', 'Clayton', 'Albrook',
            'Coco del Mar', 'Condado del Rey', 'Panama Pacifico', 'Boquete',
            'Coronado', 'Chorrera', 'Arraijan', 'Juan Diaz', 'Betania',
            'Calidonia', 'Parque Lefevre', 'Rio Abajo', 'Pedregal',
            'Santa Maria', 'Punta Paitilla', 'Avenida Balboa', 'Marbella',
        ]
        for el in soup.find_all(['span', 'div', 'a']):
            t = el.get_text(strip=True)
            for area in areas:
                if area.lower() in t.lower() and len(t) < 100:
                    return t
        for el in soup.find_all(['span', 'div']):
            t = el.get_text(strip=True)
            if ('Panama' in t or 'Panam' in t) and 10 < len(t) < 80:
                return t
        return ''


if __name__ == '__main__':
    print('SCRAPER ENCUENTRA24 PANAMA v4')
    print('Paginacion con boton Next page (d3-pagination__arrow--next)')
    print('Se abrira Chrome. NO LO CIERRES.\n')
    scraper = Encuentra24Scraper()
    scraper.run(max_pages=30)