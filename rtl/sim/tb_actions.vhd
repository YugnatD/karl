library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.env.all;
entity tb_actions is end entity;
architecture a of tb_actions is signal clk, v, show : std_logic := '0'; signal t : unsigned(8 downto 0) := (others => '0'); signal led, dg : std_logic_vector(15 downto 0); signal on4 : std_logic_vector(3 downto 0); signal sh : unsigned(2 downto 0); signal ton : std_logic; signal per : unsigned(7 downto 0); signal c : std_logic_vector(2 downto 0);
  type iv is array (natural range <>) of integer;
begin clk <= not clk after 5 ns; u : entity work.actions generic map (TICKS => 50) port map (clk, t, v, led, show, sh, c, dg, on4, ton, per);
  process
    procedure go(x : iv) is begin for i in x'range loop wait until falling_edge(clk); t <= to_unsigned(x(i), 9); v <= '1'; end loop; wait until falling_edge(clk); v <= '0'; wait until falling_edge(clk); end procedure;
  begin
    go((3, 7, 10, 22, 100, 0)); assert led = x"8009" report "on" severity failure;
    go((4, 10, 99, 7)); assert led = x"8001" report "off / texte referme l'action" severity failure;
    go((5, 6, 100, 0)); assert led = x"7FFE" report "toggle all" severity failure;
    go((4, 6, 0)); assert led = x"0000" report "off all" severity failure;
    go((23, 29, 35, 100, 0)); assert show = '1' and sh = 4 and c = "101" report "vga" severity failure;
    go((37, 11, 9, 100, 0)); assert dg(7 downto 0) = x"42" and on4 = "0011" and led = x"0000" report "seg" severity failure;
    go((24, 38, 0)); assert show = '0' and on4 = "0000" report "clear" severity failure;
    go((41, 8, 42, 100, 0)); assert led = x"0001" and ton = '1' and per = 1 report "every inc" severity failure;
    wait for 500 ns * 5 + 60 ns; assert led = x"0006" report "5 ticks " & to_hstring(led) severity failure;
    go((0 => 3)); wait for 1000 ns; assert led = x"0006" report "pas de rejeu au milieu d'une action" severity failure;
    go((22, 100)); wait for 100 ns; assert led = x"8007" report "rejeu apres l'action " & to_hstring(led) severity failure;
    go((43, 100, 0)); wait for 2000 ns; assert led = x"8007" and ton = '0' report "stop" severity failure;
    go((4, 6, 41, 8, 9, 5, 7, 10, 100, 0)); assert led = x"0009" and per = 12 report "clignote" severity failure;
    wait for 500 ns * 12 + 60 ns; assert led = x"0000" report "clignote 1 " & to_hstring(led) severity failure; wait for 500 ns * 12; assert led = x"0009" severity failure;
    report "actions OK"; finish; end process;
end architecture;
